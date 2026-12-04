from __future__ import annotations

from app.llm.gateway import LLMGateway
from app.models import ActiveModelMetadata, DomainConfig, ExtractedClaim, IngestedDocument


def extract_all_claims(
    documents: list[IngestedDocument],
    domain: DomainConfig,
    gateway: LLMGateway,
) -> tuple[list[ExtractedClaim], ActiveModelMetadata]:
    all_claims: list[ExtractedClaim] = []
    last_meta = gateway.current_status_metadata()

    for doc in documents:
        doc_claims, meta = gateway.extract_claims(doc, domain)
        all_claims.extend(doc_claims)
        last_meta = meta

    return all_claims, last_meta
