# TrustChain AI — Self-Auditing AI Decision Engine

**TrustChain AI** is a domain-agnostic, hybrid neuro-symbolic decision engine that actively audits its own evidence before finalizing decisions, emits tamper-evident SHA-256 hash-chained **Proof Bundles**, and closes the accountability loop via backward root-cause error attribution and damped EWMA source-trust recalibration.

## Architecture (6 Layers)

1. **Grounded Evidence Ingestion (`backend/app/engine/ingestion.py`, `extractor.py`, `verifier.py`)**: Local PDF/text/JSON parsing (`pypdf`), provider-agnostic structured LLM extraction (Groq primary → Gemini fallback → deterministic offline mode), and deterministic verbatim-quote verification flagging `UNVERIFIED_EXTRACTION`.
2. **Provenance-First Evidence Graph (`backend/app/engine/graph_builder.py`)**: `NetworkX` Directed Acyclic Graph (DAG) attaching calibrated source trust weights and typed edges (`SUPPORTS`, `CONTRADICTS`, `DEPENDS_ON`).
3. **Two-Tier Pre-Decision Auditor (`backend/app/engine/auditor.py`)**: Tier-1 deterministic cross-source numeric/field conflict rules, Tier-2 topic-grouped batched semantic contradiction checks, and schema-driven missing-information detection (`evidence_coverage`).
4. **Policy-Constrained Decision & Confidence Engine (`backend/app/engine/policy.py`, `confidence.py`)**: Swappable YAML Domain Configs (`backend/configs/loan_underwriting_v1.2.yaml` and `backend/configs/vendor_risk_v1.0.yaml`), deterministic hard compliance overrides, decomposed mathematical confidence ($E_{\text{cov}}$, $S_{\text{rel}}$, $P_{\text{conf}}$, $H_{\text{cal}}$), and $\tau_{\text{risk}}$ escalation gating.
5. **Tamper-Evident Audit Trail (`backend/app/engine/proof_bundle.py`, `backend/app/db/`)**: Canonical JSON SHA-256 hash-chained Proof Bundles (`prev_hash` → `bundle_hash`) stored in SQLite (PostgreSQL-compatible SQLAlchemy JSON schema) with chain integrity verification.
6. **Closed-Loop Attribution & Damped Calibration (`backend/app/engine/attribution.py`, `calibration.py`)**: Backward Proof Bundle traversal across 5 root-cause categories (`DATA_SOURCE_ERROR`, `CONFLICT_MISHANDLING`, `POLICY_GAP`, `REASONING_FAILURE`, `EXTERNAL_SHOCK`) with damped EWMA updates capped at $\Delta_{\max}$ and zero-penalty protection for `EXTERNAL_SHOCK`.

## Quick Start

### 1. Environment Configuration

Copy `.env.example` to `.env` (optional — when no API keys are provided, the engine automatically runs in deterministic offline mode and displays `OFFLINE · DETERMINISTIC` in the Top Bar):

```bash
cp .env.example .env
# Optionally populate GROQ_API_KEY (primary) and GEMINI_API_KEY (fallback)
```

### 2. Backend (FastAPI on `:8000`)

```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000
```

Run the backend test suite:

```bash
backend/.venv/bin/pytest backend/tests/ -v
```

### 3. Frontend Decision Inspector (Next.js on `:3000`)

```bash
npm --prefix frontend install
npm --prefix frontend run dev
```

Open `http://localhost:3000` in your browser.

## 3-Act Live Demo Walkthrough

1. **Act 1 — Clean Approval**: Click `Act 1` in the top bar. All 6 Loan Underwriting fields verify cleanly with `0 Conflicts` and `~92%` confidence, rendering the collapsed **Verified Proof Badge** with a downloadable SHA-256 Proof Bundle (`Inspect Audit Trail →` expands on demand).
2. **Act 2 — Conflict & Missing Info**: Click `Act 2`. Declared income (`$9,500`) contradicts the bank statement (`$6,400`) and mandatory `KYC_ID_PROOF` is absent. The inspector auto-expands into `ESCALATE_TO_HUMAN`, highlighting the red `CONTRADICTS` edge, dashed `MISSING: KYC_ID_PROOF` node, and conflict penalty in the Decomposed Confidence Meter.
3. **Act 3 — Closed-Loop Outcome Learning**: Click `Act 3`, then click `Simulate Post-Decision Outcome`, inject **Loan Defaulted — Stale Third-Party Income API**, and inspect the Attribution Diff (`DATA_SOURCE_ERROR`, `third_party_income_api: 0.85 → 0.73 (-0.12)`). Click **Re-Run Similar Application** to observe the updated `W: 0.73` node and lower calibrated confidence score. Injecting **External Job Loss** triggers `EXTERNAL_SHOCK` with `0.00` trust weight change.
4. **Domain Swap**: Switch the Top Bar domain selector to `Vendor Risk Approval v1.0` and trigger `Act 1` or `Act 2` to run the same core engine on a completely different YAML schema.
