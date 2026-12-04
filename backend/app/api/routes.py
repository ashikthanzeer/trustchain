from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile

from app.config_loader import DomainConfigError
from app.engine.ingestion import IngestionError, ingest_uploaded_file
from app.engine.pipeline import TrustChainEngine
from app.models import (
    ActiveModelMetadata,
    ChainVerificationResult,
    DecisionRequest,
    DomainConfig,
    OutcomeAttributionResult,
    OutcomeSubmission,
    ProofBundle,
    ProofBundleSummary,
    SourceTrustRecord,
)
from fixtures.demo_scenarios import DEMO_ACT_ALIASES, DEMO_SCENARIOS

router = APIRouter(prefix="/api/v1", tags=["trustchain"])


def _get_engine(request: Request) -> TrustChainEngine:
    return request.app.state.engine


@router.get("/health")
def health(request: Request) -> dict:
    engine = _get_engine(request)
    meta: ActiveModelMetadata = engine.gateway.current_status_metadata()
    chain = engine.repository.verify_chain()
    return {
        "status": "ok",
        "model": meta.model_dump(mode="json"),
        "chain_valid": chain.valid,
        "bundle_count": chain.checked_count,
    }


@router.get("/domains", response_model=list[DomainConfig])
def list_domains(request: Request) -> list[DomainConfig]:
    engine = _get_engine(request)
    return engine.registry.list_domains()


@router.post("/decisions", response_model=ProofBundle)
def create_decision(payload: DecisionRequest, request: Request) -> ProofBundle:
    engine = _get_engine(request)
    try:
        return engine.evaluate_documents(
            domain_id=payload.domain_id,
            documents=payload.documents,
            scenario_label=payload.scenario_label,
        )
    except (DomainConfigError, IngestionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/decisions/upload", response_model=ProofBundle)
async def upload_decision_files(
    request: Request,
    domain_id: str = Form("loan_underwriting_v1.2"),
    scenario_label: Optional[str] = Form(None),
    source_ids: str = Form(...),
    files: list[UploadFile] = File(...),
) -> ProofBundle:
    engine = _get_engine(request)
    try:
        parsed_source_ids = json.loads(source_ids) if source_ids.strip().startswith("[") else [
            s.strip() for s in source_ids.split(",") if s.strip()
        ]
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid source_ids parameter: {exc}") from exc

    if not files:
        raise HTTPException(status_code=400, detail="At least one file must be uploaded")

    ingested_docs = []
    try:
        for idx, upload in enumerate(files):
            file_bytes = await upload.read()
            src_id = (
                parsed_source_ids[idx]
                if idx < len(parsed_source_ids)
                else (upload.filename or f"document_{idx + 1}").rsplit(".", 1)[0]
            )
            doc = ingest_uploaded_file(
                source_id=src_id,
                filename=upload.filename or f"{src_id}.txt",
                file_bytes=file_bytes,
                content_type=upload.content_type or "application/octet-stream",
            )
            ingested_docs.append(doc)
        return engine.evaluate_ingested_documents(
            domain_id=domain_id,
            ingested_docs=ingested_docs,
            scenario_label=scenario_label or "Custom Document Upload",
        )
    except (DomainConfigError, IngestionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/demos/{act}", response_model=ProofBundle)
def run_demo_scenario(act: str, request: Request, domain_id: Optional[str] = None) -> ProofBundle:
    engine = _get_engine(request)
    key = DEMO_ACT_ALIASES.get(act.lower(), act.lower())

    # Allow domain-aware demo shortcuts when viewing vendor_risk_v1.0
    if domain_id == "vendor_risk_v1.0" and key in {"act1", "act2"}:
        key = "vendor_clean" if key == "act1" else "vendor_conflict"

    if key not in DEMO_SCENARIOS:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown demo scenario '{act}'. Available: {', '.join(DEMO_SCENARIOS.keys())}",
        )
    spec = DEMO_SCENARIOS[key]
    return engine.evaluate_documents(
        domain_id=spec["domain_id"],
        documents=spec["documents"],
        scenario_label=spec["scenario_label"],
    )


@router.get("/bundles", response_model=list[ProofBundleSummary])
def list_bundles(request: Request, limit: int = 50) -> list[ProofBundleSummary]:
    engine = _get_engine(request)
    return engine.repository.list_bundle_summaries(limit=limit)


@router.get("/bundles/verify", response_model=ChainVerificationResult)
def verify_chain(request: Request) -> ChainVerificationResult:
    engine = _get_engine(request)
    return engine.repository.verify_chain()


@router.get("/bundles/{decision_id}", response_model=ProofBundle)
def get_bundle(decision_id: str, request: Request) -> ProofBundle:
    engine = _get_engine(request)
    bundle = engine.repository.get_bundle(decision_id)
    if bundle is None:
        raise HTTPException(status_code=404, detail=f"Proof Bundle '{decision_id}' not found")
    return bundle


@router.get("/bundles/{decision_id}/export")
def export_bundle(decision_id: str, request: Request) -> Response:
    engine = _get_engine(request)
    bundle = engine.repository.get_bundle(decision_id)
    if bundle is None:
        raise HTTPException(status_code=404, detail=f"Proof Bundle '{decision_id}' not found")
    formatted = json.dumps(bundle.model_dump(mode="json"), indent=2, ensure_ascii=False)
    return Response(
        content=formatted,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="trustchain_proof_{decision_id}.json"'
        },
    )


@router.post("/outcomes", response_model=OutcomeAttributionResult)
def submit_outcome(submission: OutcomeSubmission, request: Request) -> OutcomeAttributionResult:
    engine = _get_engine(request)
    try:
        return engine.submit_outcome(submission)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except DomainConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/outcomes", response_model=list[OutcomeAttributionResult])
def list_outcomes(request: Request, decision_id: Optional[str] = None) -> list[OutcomeAttributionResult]:
    engine = _get_engine(request)
    return engine.repository.list_outcomes(decision_id=decision_id)


@router.get("/sources", response_model=list[SourceTrustRecord])
def list_sources(request: Request, domain_id: Optional[str] = None) -> list[SourceTrustRecord]:
    engine = _get_engine(request)
    return engine.repository.list_source_records(domain_id=domain_id)


@router.post("/demo/reset")
def reset_demo_state(request: Request) -> dict:
    engine = _get_engine(request)
    engine.repository.reset_all(engine.registry.list_domains())
    return {"status": "reset_complete", "domains": [d.domain_id for d in engine.registry.list_domains()]}
