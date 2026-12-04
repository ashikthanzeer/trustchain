from __future__ import annotations

import re

from app.models import (
    DomainConfig,
    ExtractedClaim,
    IngestedDocument,
    VerificationStatus,
    VerifiedClaim,
)


def _normalize_for_substring(text: str) -> str:
    """Normalize whitespace and smart quotes without altering numbers or wording."""
    replaced = (
        text.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2013", "-")
        .replace("\u2014", "-")
    )
    return re.sub(r"\s+", " ", replaced).strip()


def verify_quote_in_source(verbatim_quote: str, raw_source_text: str) -> bool:
    quote = verbatim_quote.strip()
    if not quote or not raw_source_text.strip():
        return False

    # 1. Exact substring match
    if quote in raw_source_text:
        return True

    # 2. Whitespace & smart-quote normalized exact match (case-insensitive)
    norm_quote = _normalize_for_substring(quote)
    norm_source = _normalize_for_substring(raw_source_text)
    if norm_quote and norm_quote.lower() in norm_source.lower():
        return True

    # 3. Token-boundary whitespace regex fallback
    tokens = [re.escape(tok) for tok in norm_quote.split(" ") if tok]
    if tokens:
        pattern = r"\s+".join(tokens)
        if re.search(pattern, raw_source_text, flags=re.IGNORECASE):
            return True

    return False


def verify_extracted_claims(
    claims: list[ExtractedClaim],
    documents: list[IngestedDocument],
    domain: DomainConfig,
    source_weights: dict[str, float],
) -> tuple[list[VerifiedClaim], list[str]]:
    doc_by_source: dict[str, list[IngestedDocument]] = {}
    for doc in documents:
        doc_by_source.setdefault(doc.source_id, []).append(doc)

    field_map = domain.field_map()
    source_map = domain.source_map()
    unverified_mult = domain.confidence.unverified_weight_multiplier

    verified_claims: list[VerifiedClaim] = []
    warnings: list[str] = []

    for idx, claim in enumerate(claims, start=1):
        matching_docs = doc_by_source.get(claim.source_id, [])
        is_grounded = any(verify_quote_in_source(claim.verbatim_quote, d.raw_text) for d in matching_docs)

        default_base = source_map[claim.source_id].base_trust_weight if claim.source_id in source_map else 0.70
        base_weight = round(source_weights.get(claim.source_id, default_base), 4)

        if is_grounded:
            status = VerificationStatus.VERIFIED
            effective_weight = base_weight
            warning = None
        else:
            status = VerificationStatus.UNVERIFIED_EXTRACTION
            effective_weight = round(base_weight * unverified_mult, 4)
            warning = (
                f"UNVERIFIED_EXTRACTION: quote for '{claim.field_name}' from '{claim.source_id}' "
                f"not found in raw source text."
            )
            warnings.append(warning)

        topic = field_map[claim.field_name].topic if claim.field_name in field_map else None
        node_id = f"ev_{claim.source_id}_{claim.field_name}_{idx}"

        verified_claims.append(
            VerifiedClaim(
                node_id=node_id,
                field_name=claim.field_name,
                raw_claim=claim.raw_claim,
                normalized_value=claim.normalized_value,
                source_id=claim.source_id,
                timestamp=claim.timestamp,
                verbatim_quote=claim.verbatim_quote,
                verification_status=status,
                base_source_trust_weight=base_weight,
                effective_trust_weight=effective_weight,
                warning=warning,
                topic=topic,
            )
        )

    return verified_claims, warnings
