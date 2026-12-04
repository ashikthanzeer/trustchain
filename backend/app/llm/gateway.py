from __future__ import annotations

import json
import os
import re
from typing import Any, Callable, Optional

from app.models import (
    ActiveModelMetadata,
    ConflictSeverity,
    DomainConfig,
    ExtractedClaim,
    FieldSchema,
    IngestedDocument,
    VerifiedClaim,
)


class LLMProviderError(RuntimeError):
    """Raised when an external LLM provider call fails (rate limit, timeout, 5xx, invalid JSON)."""


def _parse_numeric(raw: str) -> float | int:
    cleaned = raw.replace(",", "").replace("$", "").replace("%", "").strip()
    val = float(cleaned)
    return int(val) if val.is_integer() else round(val, 4)


def _normalize_value(value: Any, field_schema: FieldSchema) -> Any:
    if value is None:
        return None
    if field_schema.field_type == "number":
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return int(value) if float(value).is_integer() else round(float(value), 4)
        return _parse_numeric(str(value))
    if field_schema.field_type == "boolean":
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in {"true", "yes", "1", "verified", "pass", "passed"}
    return str(value).strip()


def _strip_json_fences(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
    return stripped.strip()


def deterministic_extract_claims(doc: IngestedDocument, domain: DomainConfig) -> list[ExtractedClaim]:
    """Deterministic regex/key-value extractor used in offline mode and tests."""
    claims: list[ExtractedClaim] = []
    seen_fields: set[str] = set()

    for field in domain.fields:
        # 1. Try domain-configured extraction regex patterns first
        for pattern in field.extraction_patterns:
            match = re.search(pattern, doc.raw_text, flags=re.IGNORECASE)
            if match:
                raw_val = match.group(1).strip()
                # Use the exact matched span as the verbatim quote
                quote = match.group(0).strip()
                try:
                    norm_val = _normalize_value(raw_val, field)
                except ValueError:
                    continue
                claims.append(
                    ExtractedClaim(
                        field_name=field.name,
                        raw_claim=f"{field.label}: {raw_val}",
                        normalized_value=norm_val,
                        source_id=doc.source_id,
                        timestamp=doc.timestamp,
                        verbatim_quote=quote,
                    )
                )
                seen_fields.add(field.name)
                break

        if field.name in seen_fields:
            continue

        # 2. Fallback: exact key: value line match (for structured JSON-flattened or key:value docs)
        kv_pattern = rf"(?im)^\s*{re.escape(field.name)}\s*[:=]\s*([^\n]+)$"
        kv_match = re.search(kv_pattern, doc.raw_text)
        if kv_match:
            raw_val = kv_match.group(1).strip().strip('"').strip("'")
            quote = kv_match.group(0).strip()
            try:
                norm_val = _normalize_value(raw_val, field)
            except ValueError:
                continue
            claims.append(
                ExtractedClaim(
                    field_name=field.name,
                    raw_claim=f"{field.label}: {raw_val}",
                    normalized_value=norm_val,
                    source_id=doc.source_id,
                    timestamp=doc.timestamp,
                    verbatim_quote=quote,
                )
            )
            seen_fields.add(field.name)

    return claims


_NEGATIVE_EMPLOYMENT_TERMS = (
    "terminated",
    "laid off",
    "unemployed",
    "resigned",
    "inactive",
    "suspended",
    "furloughed",
    "no longer employed",
)
_POSITIVE_EMPLOYMENT_TERMS = (
    "full-time",
    "active",
    "employed",
    "permanent",
    "salaried",
    "verified active",
)
_NEGATIVE_SECURITY_TERMS = ("expired", "revoked", "failed", "non-compliant", "none", "unverified")
_POSITIVE_SECURITY_TERMS = ("certified", "valid", "active", "compliant", "type ii passed", "clean")


def deterministic_semantic_contradiction_check(
    topic: str,
    claims: list[VerifiedClaim],
) -> list[dict[str, Any]]:
    """Deterministic topic-grouped semantic contradiction detector for offline/fallback execution."""
    if len(claims) < 2:
        return []

    pos_terms = _POSITIVE_SECURITY_TERMS if "security" in topic.lower() else _POSITIVE_EMPLOYMENT_TERMS
    neg_terms = _NEGATIVE_SECURITY_TERMS if "security" in topic.lower() else _NEGATIVE_EMPLOYMENT_TERMS

    positives: list[VerifiedClaim] = []
    negatives: list[VerifiedClaim] = []

    for c in claims:
        text = f"{c.normalized_value} {c.raw_claim} {c.verbatim_quote}".lower()
        is_neg = any(term in text for term in neg_terms)
        is_pos = (not is_neg) and any(term in text for term in pos_terms)
        if is_neg:
            negatives.append(c)
        elif is_pos:
            positives.append(c)

    contradictions: list[dict[str, Any]] = []
    for p in positives:
        for n in negatives:
            if p.source_id == n.source_id:
                continue
            contradictions.append(
                {
                    "node_ids": [p.node_id, n.node_id],
                    "severity": ConflictSeverity.HIGH.value,
                    "explanation": (
                        f"Semantic contradiction on topic '{topic}': "
                        f"{p.source_id} indicates '{p.normalized_value}' while "
                        f"{n.source_id} indicates '{n.normalized_value}'."
                    ),
                }
            )
    return contradictions


class LLMGateway:
    """Provider-agnostic inference layer: Groq primary -> Gemini fallback -> deterministic offline."""

    def __init__(
        self,
        groq_api_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
        offline_mode: Optional[bool] = None,
        groq_extraction_model: Optional[str] = None,
        groq_semantic_model: Optional[str] = None,
        gemini_fallback_model: Optional[str] = None,
        groq_caller: Optional[Callable[[str, str, str], str]] = None,
        gemini_caller: Optional[Callable[[str, str], str]] = None,
    ) -> None:
        self.groq_api_key = groq_api_key if groq_api_key is not None else os.getenv("GROQ_API_KEY", "").strip()
        self.gemini_api_key = gemini_api_key if gemini_api_key is not None else os.getenv("GEMINI_API_KEY", "").strip()
        env_offline = os.getenv("TRUSTCHAIN_OFFLINE_MODE", "false").strip().lower() == "true"
        self.offline_mode = offline_mode if offline_mode is not None else env_offline
        self.groq_extraction_model = groq_extraction_model or os.getenv(
            "GROQ_EXTRACTION_MODEL", "llama-3.1-8b-instant"
        )
        self.groq_semantic_model = groq_semantic_model or os.getenv(
            "GROQ_SEMANTIC_MODEL", "llama-3.3-70b-versatile"
        )
        self.gemini_fallback_model = gemini_fallback_model or os.getenv(
            "GEMINI_FALLBACK_MODEL", "gemini-2.5-flash"
        )
        self._groq_caller = groq_caller
        self._gemini_caller = gemini_caller

    @property
    def is_offline(self) -> bool:
        has_groq = bool(self.groq_api_key or self._groq_caller)
        has_gemini = bool(self.gemini_api_key or self._gemini_caller)
        return self.offline_mode or (not has_groq and not has_gemini)

    def current_status_metadata(self) -> ActiveModelMetadata:
        if self.is_offline:
            return ActiveModelMetadata(
                provider="offline",
                extraction_model="deterministic-regex",
                semantic_model="deterministic-rules",
                fallback_triggered=False,
                badge_label="OFFLINE · DETERMINISTIC",
            )
        if self.groq_api_key or self._groq_caller:
            return ActiveModelMetadata(
                provider="groq",
                extraction_model=self.groq_extraction_model,
                semantic_model=self.groq_semantic_model,
                fallback_triggered=False,
                badge_label="GROQ · LLAMA-3.3",
            )
        return ActiveModelMetadata(
            provider="gemini",
            extraction_model=self.gemini_fallback_model,
            semantic_model=self.gemini_fallback_model,
            fallback_triggered=False,
            badge_label="GEMINI · 2.5-FLASH",
        )

    def _call_groq(self, model: str, system_prompt: str, user_prompt: str) -> str:
        if self._groq_caller is not None:
            return self._groq_caller(model, system_prompt, user_prompt)
        if not self.groq_api_key:
            raise LLMProviderError("GROQ_API_KEY not configured")
        try:
            from openai import OpenAI

            client = OpenAI(
                api_key=self.groq_api_key,
                base_url="https://api.groq.com/openai/v1",
                timeout=20.0,
            )
            response = client.chat.completions.create(
                model=model,
                temperature=0.0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            content = response.choices[0].message.content or ""
            if not content.strip():
                raise LLMProviderError("Groq returned empty content")
            return content
        except Exception as exc:
            raise LLMProviderError(f"Groq inference failed: {exc}") from exc

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> str:
        if self._gemini_caller is not None:
            return self._gemini_caller(system_prompt, user_prompt)
        if not self.gemini_api_key:
            raise LLMProviderError("GEMINI_API_KEY not configured")
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=self.gemini_api_key)
            response = client.models.generate_content(
                model=self.gemini_fallback_model,
                contents=f"{system_prompt}\n\n{user_prompt}",
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    response_mime_type="application/json",
                ),
            )
            text = getattr(response, "text", "") or ""
            if not text.strip():
                raise LLMProviderError("Gemini returned empty content")
            return text
        except Exception as exc:
            raise LLMProviderError(f"Gemini inference failed: {exc}") from exc

    def _invoke_json(
        self,
        groq_model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> tuple[dict[str, Any], ActiveModelMetadata]:
        fallback_reason: Optional[str] = None

        if self.groq_api_key or self._groq_caller:
            try:
                raw = self._call_groq(groq_model, system_prompt, user_prompt)
                parsed = json.loads(_strip_json_fences(raw))
                return parsed, ActiveModelMetadata(
                    provider="groq",
                    extraction_model=self.groq_extraction_model,
                    semantic_model=self.groq_semantic_model,
                    fallback_triggered=False,
                    badge_label="GROQ · LLAMA-3.3",
                )
            except Exception as exc:
                fallback_reason = str(exc)

        if self.gemini_api_key or self._gemini_caller:
            try:
                raw = self._call_gemini(system_prompt, user_prompt)
                parsed = json.loads(_strip_json_fences(raw))
                return parsed, ActiveModelMetadata(
                    provider="gemini",
                    extraction_model=self.gemini_fallback_model,
                    semantic_model=self.gemini_fallback_model,
                    fallback_triggered=fallback_reason is not None,
                    fallback_reason=fallback_reason,
                    badge_label="GEMINI · FALLBACK" if fallback_reason else "GEMINI · 2.5-FLASH",
                )
            except Exception as exc:
                fallback_reason = f"{fallback_reason}; Gemini: {exc}" if fallback_reason else str(exc)

        raise LLMProviderError(fallback_reason or "No LLM provider available")

    def extract_claims(
        self,
        doc: IngestedDocument,
        domain: DomainConfig,
    ) -> tuple[list[ExtractedClaim], ActiveModelMetadata]:
        if self.is_offline:
            return deterministic_extract_claims(doc, domain), self.current_status_metadata()

        field_specs = [
            {"name": f.name, "label": f.label, "type": f.field_type, "unit": f.unit}
            for f in domain.fields
        ]
        system_prompt = (
            "You are a precision forensic evidence extractor. Extract ONLY facts explicitly present "
            "in the provided source text. For each extracted claim, copy an EXACT contiguous substring "
            "from the source text into `verbatim_quote`. Never invent or guess missing fields. "
            'Return JSON: {"claims": [{"field_name": str, "raw_claim": str, "normalized_value": number|string|bool, "verbatim_quote": str}]}.'
        )
        user_prompt = (
            f"Domain: {domain.name} ({domain.domain_id})\n"
            f"Allowed fields: {json.dumps(field_specs)}\n"
            f"Source ID: {doc.source_id}\n"
            f"Source Text:\n{doc.raw_text}"
        )

        try:
            payload, meta = self._invoke_json(self.groq_extraction_model, system_prompt, user_prompt)
        except LLMProviderError as exc:
            # Graceful deterministic fallback so demos never crash on network/rate limit exhaustion
            claims = deterministic_extract_claims(doc, domain)
            meta = ActiveModelMetadata(
                provider="offline",
                extraction_model="deterministic-regex",
                semantic_model="deterministic-rules",
                fallback_triggered=True,
                fallback_reason=str(exc),
                badge_label="OFFLINE · FALLBACK",
            )
            return claims, meta

        field_map = domain.field_map()
        extracted: list[ExtractedClaim] = []
        for item in payload.get("claims", []):
            fname = item.get("field_name")
            if fname not in field_map:
                continue
            quote = str(item.get("verbatim_quote", "")).strip()
            if not quote:
                continue
            try:
                norm_val = _normalize_value(item.get("normalized_value"), field_map[fname])
            except ValueError:
                continue
            extracted.append(
                ExtractedClaim(
                    field_name=fname,
                    raw_claim=str(item.get("raw_claim") or f"{field_map[fname].label}: {norm_val}"),
                    normalized_value=norm_val,
                    source_id=doc.source_id,
                    timestamp=doc.timestamp,
                    verbatim_quote=quote,
                )
            )
        return extracted, meta

    def check_semantic_contradictions(
        self,
        topic: str,
        claims: list[VerifiedClaim],
    ) -> tuple[list[dict[str, Any]], ActiveModelMetadata]:
        if len(claims) < 2 or len({c.source_id for c in claims}) < 2:
            return [], self.current_status_metadata()

        if self.is_offline:
            return deterministic_semantic_contradiction_check(topic, claims), self.current_status_metadata()

        serialized_claims = [
            {
                "node_id": c.node_id,
                "source_id": c.source_id,
                "field_name": c.field_name,
                "value": c.normalized_value,
                "quote": c.verbatim_quote,
            }
            for c in claims
        ]
        system_prompt = (
            "You are a forensic auditor detecting semantic contradictions across claims grouped under one topic. "
            "Only flag genuine contradictions between DIFFERENT sources. "
            'Return JSON: {"contradictions": [{"node_ids": [id1, id2], "severity": "low|medium|high|critical", "explanation": str}]}.'
        )
        user_prompt = f"Topic: {topic}\nClaims: {json.dumps(serialized_claims)}"

        try:
            payload, meta = self._invoke_json(self.groq_semantic_model, system_prompt, user_prompt)
            return list(payload.get("contradictions", [])), meta
        except LLMProviderError as exc:
            findings = deterministic_semantic_contradiction_check(topic, claims)
            meta = ActiveModelMetadata(
                provider="offline",
                extraction_model="deterministic-regex",
                semantic_model="deterministic-rules",
                fallback_triggered=True,
                fallback_reason=str(exc),
                badge_label="OFFLINE · FALLBACK",
            )
            return findings, meta
