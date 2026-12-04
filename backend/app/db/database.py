from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    create_engine,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Base(DeclarativeBase):
    pass


class ProofBundleRow(Base):
    __tablename__ = "proof_bundles"

    seq_id = Column(Integer, primary_key=True, autoincrement=True)
    decision_id = Column(String(64), unique=True, nullable=False, index=True)
    domain_id = Column(String(64), nullable=False, index=True)
    domain_name = Column(String(128), nullable=False)
    policy_version = Column(String(32), nullable=False)
    scenario_label = Column(String(128), nullable=True)
    verdict = Column(String(32), nullable=False)
    confidence = Column(Float, nullable=False)
    conflict_count = Column(Integer, nullable=False, default=0)
    missing_count = Column(Integer, nullable=False, default=0)
    prev_hash = Column(String(64), nullable=False)
    bundle_hash = Column(String(64), nullable=False, index=True)
    payload_json = Column(JSON, nullable=False)
    created_at = Column(String(64), nullable=False, default=_utc_now_iso)


class SourceWeightRow(Base):
    __tablename__ = "source_weights"

    domain_id = Column(String(64), primary_key=True)
    source_id = Column(String(64), primary_key=True)
    display_name = Column(String(64), nullable=False)
    trust_weight = Column(Float, nullable=False)
    base_weight = Column(Float, nullable=False)
    updated_at = Column(String(64), nullable=False, default=_utc_now_iso)


class OutcomeEventRow(Base):
    __tablename__ = "outcome_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(64), unique=True, nullable=False, index=True)
    decision_id = Column(String(64), ForeignKey("proof_bundles.decision_id"), nullable=False, index=True)
    domain_id = Column(String(64), nullable=False)
    actual_outcome = Column(String(64), nullable=False)
    mismatch = Column(Boolean, nullable=False, default=False)
    root_cause = Column(String(64), nullable=True)
    affected_source_id = Column(String(64), nullable=True)
    old_weight = Column(Float, nullable=True)
    new_weight = Column(Float, nullable=True)
    weight_delta = Column(Float, nullable=True)
    explanation = Column(Text, nullable=False)
    attribution_json = Column(JSON, nullable=False)
    created_at = Column(String(64), nullable=False, default=_utc_now_iso)


def _normalize_database_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs from Aiven, Supabase, and NeonDB for SQLAlchemy + psycopg v3."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://") and not url.startswith("postgresql+"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def build_engine(database_url: str | None = None) -> Engine:
    raw_url = database_url or os.getenv("DATABASE_URL", "sqlite:///./trustchain.db")
    url = _normalize_database_url(raw_url)
    if url.startswith("sqlite"):
        engine = create_engine(
            url,
            connect_args={"check_same_thread": False},
            future=True,
        )
    else:
        # Cloud PostgreSQL (Aiven / Supabase / NeonDB): enable pre-ping and connection recycling
        engine = create_engine(
            url,
            pool_pre_ping=True,
            pool_recycle=300,
            pool_size=5,
            max_overflow=10,
            future=True,
        )
    Base.metadata.create_all(bind=engine)
    return engine


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
