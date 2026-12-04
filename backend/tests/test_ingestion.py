import hashlib
import pytest

from app.engine.ingestion import (
    IngestionError,
    ingest_raw_document,
    ingest_uploaded_file,
)
from app.models import RawDocumentInput


def _make_minimal_pdf(text: str) -> bytes:
    """Create a valid minimal single-page PDF containing ASCII text (no external deps)."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream)} >> stream\n".encode("latin-1") + stream + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    header = b"%PDF-1.4\n"
    offsets: list[int] = []
    body = bytearray(header)
    for obj in objects:
        offsets.append(len(body))
        body.extend(obj)
    xref_pos = len(body)
    body.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    body.extend(b"0000000000 65535 f \n")
    for off in offsets:
        body.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    body.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(body)


def test_ingest_valid_pdf_bytes():
    pdf_bytes = _make_minimal_pdf("Net Monthly Payroll Deposit: $6,400.00")
    doc = ingest_uploaded_file(
        source_id="bank_statement",
        filename="statement.pdf",
        file_bytes=pdf_bytes,
        content_type="application/pdf",
    )
    assert doc.source_id == "bank_statement"
    assert "6,400.00" in doc.raw_text
    assert doc.content_sha256 == hashlib.sha256(pdf_bytes).hexdigest()
    assert doc.char_count > 0


def test_ingest_corrupted_pdf_raises():
    with pytest.raises(IngestionError, match="bank_statement"):
        ingest_uploaded_file(
            source_id="bank_statement",
            filename="corrupt.pdf",
            file_bytes=b"not a real pdf file",
            content_type="application/pdf",
        )


def test_ingest_empty_text_raises():
    with pytest.raises(IngestionError, match="empty_src"):
        ingest_raw_document(RawDocumentInput(source_id="empty_src", content="   \n\t  "))


def test_ingest_structured_json():
    raw = '{"monthly_income": 6400, "credit_score": 742}'
    doc = ingest_raw_document(
        RawDocumentInput(source_id="credit_bureau", content=raw, content_type="application/json")
    )
    assert "monthly_income: 6400" in doc.raw_text
    assert "credit_score: 742" in doc.raw_text
    assert doc.content_sha256 == hashlib.sha256(raw.encode("utf-8")).hexdigest()
