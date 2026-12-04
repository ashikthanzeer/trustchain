from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config_loader import DomainRegistry
from app.db.database import build_engine
from app.db.repository import TrustChainRepository
from app.engine.pipeline import TrustChainEngine
from app.llm.gateway import LLMGateway

load_dotenv()


def _parse_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "http://localhost:3000").strip()
    if raw == "*":
        return ["*"]
    origins = [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
    return origins or ["http://localhost:3000"]


def create_app(
    database_url: str | None = None,
    gateway: LLMGateway | None = None,
) -> FastAPI:
    app = FastAPI(
        title="TrustChain AI Decision Engine",
        version="1.0.0",
        description="Self-auditing neuro-symbolic decision engine with SHA-256 Proof Bundles and closed-loop calibration.",
    )

    cors_origins = _parse_cors_origins()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=cors_origins != ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    registry = DomainRegistry()
    db_engine = build_engine(database_url=database_url)
    repository = TrustChainRepository(db_engine)
    llm_gateway = gateway or LLMGateway()
    app.state.engine = TrustChainEngine(
        registry=registry,
        repository=repository,
        gateway=llm_gateway,
    )

    app.include_router(router)
    return app


app = create_app()
