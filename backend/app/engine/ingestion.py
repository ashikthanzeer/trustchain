from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Any

from pypdf import PdfReader

from app.models import IngestedDocument, RawDocumentInput

try:
    import pdfplumber  # type: ignore
except ImportError:  # pragma: no cover - optional fallback when pypdf handles digital PDFs
    pdfplumber = None


class IngestionError(ValueError):
    """Raised when an input document cannot be parsed or contains no extractable text."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _format_structured_json(data: Any) -> str:
    """Convert structured JSON payload into clean line-oriented text so verbatim quotes match."""
    if isinstance(data, dict):
        lines: list[str] = []
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
            else:
                lines.append(f"{k}: {v}")
        return "\n".join(lines)
    return json.dumps(data, indent=2, ensure_ascii=False)


def extract_text_from_pdf_bytes(pdf_bytes: bytes, source_id: str) -> str:
    if not pdf_bytes:
        raise IngestionError(f"Source '{source_id}' PDF file is empty")

    extracted_chunks: list[str] = []
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                extracted_chunks.append(text.strip())
    except Exception as exc:
        if pdfplumber is None:
            raise IngestionError(f"Source '{source_id}' PDF is corrupted or unreadable: {exc}") from exc

    if not extracted_chunks and pdfplumber is not None:
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    text = page.extract_text() or ""
                    if text.strip():
                        extracted_chunks.append(text.strip())
        except Exception as exc:
            raise IngestionError(f"Source '{source_id}' PDF is corrupted or unreadable: {exc}") from exc

    combined = "\n\n".join(extracted_chunks).strip()
    if not combined:
        raise IngestionError(f"Source '{source_id}' yielded zero extractable text characters")
    return combined


def ingest_raw_document(doc: RawDocumentInput) -> IngestedDocument:
    timestamp = doc.timestamp or _utc_now_iso()
    filename = doc.filename or f"{doc.source_id}.txt"
    raw_bytes = doc.content.encode("utf-8")
    content_hash = _sha256_bytes(raw_bytes)

    if doc.content_type == "application/json" or filename.lower().endswith(".json"):
        try:
            parsed = json.loads(doc.content)
            raw_text = _format_structured_json(parsed).strip()
        except json.JSONDecodeError as exc:
            raise IngestionError(f"Source '{doc.source_id}' contains invalid JSON: {exc}") from exc
    else:
        raw_text = doc.content.strip()

    if not raw_text:
        raise IngestionError(f"Source '{doc.source_id}' yielded zero extractable text characters")

    return IngestedDocument(
        source_id=doc.source_id,
        filename=filename,
        raw_text=raw_text,
        content_sha256=content_hash,
        timestamp=timestamp,
        char_count=len(raw_text),
    )


def ingest_uploaded_file(
    source_id: str,
    filename: str,
    file_bytes: bytes,
    content_type: str = "application/octet-stream",
    timestamp: str | None = None,
) -> IngestedDocument:
    ts = timestamp or _utc_now_iso()
    if not file_bytes:
        raise IngestionError(f"Source '{source_id}' uploaded file '{filename}' is empty")

    content_hash = _sha256_bytes(file_bytes)
    lower_name = filename.lower()

    if lower_name.endswith(".pdf") or content_type == "application/pdf":
        raw_text = extract_text_from_pdf_bytes(file_bytes, source_id=source_id)
    elif lower_name.endswith(".json") or content_type == "application/json":
        try:
            decoded = file_bytes.decode("utf-8")
            parsed = json.loads(decoded)
            raw_text = _format_structured_json(parsed).strip()
        except Exception as exc:
            raise IngestionError(f"Source '{source_id}' JSON file '{filename}' is invalid: {exc}") from exc
    else:
        try:
            raw_text = file_bytes.decode("utf-8").strip()
        except UnicodeDecodeError as exc:
            raise IngestionError(f"Source '{source_id}' text file '{filename}' is not valid UTF-8") from exc

    if not raw_text:
        raise IngestionError(f"Source '{source_id}' yielded zero extractable text characters")

    return IngestedDocument(
        source_id=source_id,
        filename=filename,
        raw_text=raw_text,
        content_sha256=content_hash,
        timestamp=ts,
        char_count=len(raw_text),
    )
