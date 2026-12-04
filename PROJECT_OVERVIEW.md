# TrustChain AI — Project Overview & Technical Documentation

## Project Title
**TrustChain AI — Self-Auditing Neuro-Symbolic AI Decision Engine**

---

## Problem Statement
Modern AI systems can evaluate applications, documents, and risk workflows at scale, yet organizations cannot reliably verify whether an individual AI decision is trustworthy before acting on it. Existing tooling leaves critical operational gaps:

1. **Passive, Post-Hoc Observability:** Tracing platforms (e.g., LangSmith, Arize) log prompts and outputs *after* a decision has already been executed, rather than blocking or escalating flawed decisions *before* impact.
2. **Hallucinated Extraction ("Audited Garbage"):** When an LLM extracts numbers or statuses from raw PDFs or text into downstream rule engines, a single hallucinated figure silently corrupts deterministic policy checks.
3. **Silent Conflict Smoothing:** LLMs routinely average or ignore contradictory evidence across multi-source inputs (such as self-reported income contradicting a bank statement, or a vendor questionnaire contradicting threat intelligence).
4. **Uncalibrated Confidence Scores:** Self-reported LLM confidence percentages lack mathematical grounding in evidence completeness, source reliability, or contradiction severity.
5. **Open-Loop Deployment:** Standard pipelines do not trace real-world post-decision outcomes back to specific faulty sources or distinguish preventable data errors from unforeseeable external shocks.

---

## Solution Overview
**TrustChain AI** is a domain-agnostic, hybrid neuro-symbolic decision engine that actively audits its own evidence *before* finalizing a decision, seals every execution in a tamper-evident **SHA-256 Proof Bundle**, and closes the accountability loop after deployment.

Instead of returning a black-box verdict, TrustChain AI:
- Separates probabilistic language tasks (structured claim extraction and topic-grouped semantic contradiction checks) from deterministic governance (verbatim-quote verification, numeric/exact conflict rules, policy overrides, confidence mathematics, and weight recalibration).
- Builds a provenance-first **Evidence Graph (DAG)** linking every extracted claim to its source reliability weight and verified source substring.
- Computes a transparent, **decomposed mathematical confidence score** and enforces a configurable risk escalation gate ($\tau_{\text{risk}}$).
- Presents results through an **Exception-First Decision Inspector** UI where clean approvals stay collapsed and quiet, while conflicts, missing prerequisites, and policy overrides automatically expand for human review.
- Traces delayed real-world outcomes backward through persisted Proof Bundles to attribute root causes across five categories and safely recalibrate source trust weights via **damped EWMA**.

---

## Key Features

1. **Grounded Evidence Ingestion & Verbatim Quote Verification (`Layer 1`)**
   - Parses local PDF, TXT, and JSON inputs (`pypdf` with `pdfplumber` fallback) and computes input SHA-256 hashes.
   - Extracts typed claims paired with mandatory `verbatim_quote` strings.
   - Deterministically verifies every quote against raw source text (exact substring, whitespace/smart-quote normalized match, and token-boundary regex). Unmatched extractions are flagged `UNVERIFIED_EXTRACTION`, penalized (`0.50×` weight multiplier), and barred from passing deterministic policies.

2. **Provenance-First Evidence Graph (`Layer 2`)**
   - Constructs a `NetworkX` Directed Acyclic Graph (`nx.DiGraph`) across three logical tiers: Tier 0 (`evidence` & `missing` nodes), Tier 1 (`criterion` nodes), and Tier 2 (`decision_final`), enforcing acyclicity (`nx.is_directed_acyclic_graph`).
   - Serializes typed edges (`SUPPORTS`, `CONTRADICTS`, `DEPENDS_ON`) and renders a clean, interactive 2-column **Evidence Map** in React Flow with `All Claims` / `Issues Only` filtering and click-to-inspect source quotes.

3. **Two-Tier Pre-Decision Auditor & Gap Detector (`Layer 3`)**
   - **Tier 1 (Deterministic Rules):** Cross-source checks for `relative_tolerance`, `absolute_tolerance`, and `exact_match`.
   - **Tier 2 (Batched Semantic Checks):** Groups claims by domain `semantic_topics` (e.g., `employment_status`, `security_posture`) to catch non-numeric contradictions in one call per topic instead of $O(n^2)$ pairwise comparisons.
   - **Completeness Detector:** Measures `evidence_coverage` against required domain schema fields and emits explicit `MISSING` nodes for absent prerequisites.

4. **Deterministic Policy Overrides & Decomposed Confidence Engine (`Layer 4`)**
   - Enforces YAML-configured hard compliance rules (`min`, `max`, `equals`, `in`, `not_in`, `must_be_verified`, `ratio_max`) that deterministically override verdicts to `REJECT` or `ESCALATE_TO_HUMAN`.
   - Computes transparent composite confidence:
     $$C = \operatorname{clip}\big(w_1 \cdot E_{\text{cov}} + w_2 \cdot S_{\text{rel}} - w_3 \cdot P_{\text{conf}} + w_4 \cdot H_{\text{cal}},\ 0,\ 1\big)$$
   - Escalates automatically if $C < \tau_{\text{risk}}$, any high/critical conflict remains unresolved, or critical required fields are missing.

5. **Tamper-Evident SHA-256 Hash-Chained Proof Bundles (`Layer 5`)**
   - Canonicalizes each `ProofBundlePayload` (`sort_keys=True`, compact separators) and computes its SHA-256 `bundle_hash` chained to `prev_hash` (from `0`×64 genesis) inside an atomic transaction.
   - Supports one-click chain integrity verification (`GET /api/v1/bundles/verify`) and downloadable JSON Proof Bundles (`GET /api/v1/bundles/{decision_id}/export`).

6. **Closed-Loop Root-Cause Attribution & Damped Calibration (`Layer 6`)**
   - Traces post-decision outcome mismatches backward through the stored Proof Bundle and classifies failures into five prioritized categories:
     1. `EXTERNAL_SHOCK` — Unforeseeable post-decision event (zero penalty to source weights or $H_{\text{cal}}$).
     2. `DATA_SOURCE_ERROR` — Post-mortem facts falsify a specific source claim.
     3. `CONFLICT_MISHANDLING` — A flagged contradiction was under-penalized.
     4. `POLICY_GAP` — 100% evidence coverage and all policies passed, indicating permissive thresholds.
     5. `REASONING_FAILURE` — Fallback synthesis divergence.
   - On `DATA_SOURCE_ERROR`, applies a damped EWMA update capped at $\Delta_{\max}$:
     $$S_{t+1} = \max\Big(S_{\min},\ S_t - \min\big(\alpha (S_t - y_{\text{obs}}),\ \Delta_{\max}\big)\Big)$$

7. **Domain-Agnostic Swappable YAML Configs & Exception-First UI**
   - Ships with two live operational domains—**Loan Underwriting v1.2** and **Vendor Risk Approval v1.0**—switchable at runtime without changing engine code.
   - Designed in a "Forensic Precision Dark" aesthetic (`#090A0C` canvas, `Geist` + `JetBrains Mono` tabular numbers) with keyboard shortcuts (`1`/`2`/`3` walkthrough, `↑`/`↓` history, `Esc` close drawers).

---

## Technology Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Backend API & Orchestration** | Python, FastAPI (`>=0.115.0`), Uvicorn, Pydantic (`>=2.10.0`), `pydantic-settings`, `python-multipart` |
| **Document Parsing** | `pypdf` (`>=5.1.0`), `pdfplumber` (optional fallback) |
| **Graph & Rule Engine** | `NetworkX` (`>=3.4.0`), `PyYAML` (`>=6.0.2`), `hashlib` (SHA-256) |
| **Persistence & Audit Storage** | SQLAlchemy (`>=2.0.36`), SQLite default (`sqlite:///./trustchain.db`) with PostgreSQL-compatible JSON schema |
| **LLM Inference & Fallback** | `openai` SDK (`>=1.55.0`, pointed to Groq API), `google-genai` SDK (`>=1.0.0`, Gemini API), deterministic regex/rules offline fallback |
| **Frontend Decision Inspector** | Next.js (`^15.3.0`), React (`^19.0.0`), TypeScript (`^5.8.0`), Tailwind CSS v4 (`^4.1.0`), `@xyflow/react` (`^12.6.0`), `lucide-react` |
| **Testing** | `pytest` (`>=8.3.0`), `httpx` (`>=0.28.0`) — 13 backend test suites covering API, pipeline, auditor, verifier, policy, confidence, calibration, proof bundle, ingestion, graph builder, config loader, LLM gateway, and models |

---

## Technical Architecture & Workflow

```text
[Raw Inputs: PDF / TXT / JSON via UI, API, or Demo Fixtures]
       │  (SHA-256 content hash + local text extraction via pypdf / pdfplumber)
       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 1: Grounded Extraction & Deterministic Verification               │
│   - LLMGateway (Groq llama-3.1-8b-instant -> Gemini 2.5 Flash -> Regex) │
│   - verifier.py checks verbatim_quote substring in raw source text      │
│   - Unmatched quotes flagged UNVERIFIED_EXTRACTION (0.50x trust)        │
└─────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 3: Two-Tier Pre-Decision Auditor & Completeness Detector          │
│   - Tier 1: relative_tolerance / absolute_tolerance / exact_match       │
│   - Tier 2: topic-grouped batched semantic check (llama-3.3-70b / rules)│
│   - Missing Info Detector: computes evidence_coverage vs YAML schema    │
└─────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 4: Deterministic Policy Engine & Decomposed Confidence            │
│   - Evaluates hard rules (REJECT / ESCALATE_TO_HUMAN overrides)         │
│   - Computes C = clip(w1*E_cov + w2*S_rel - w3*P_conf + w4*H_cal, 0, 1) │
│   - Escalates if C < tau_risk, high/critical conflicts, or missing crit │
└─────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 2: Provenance-First Evidence Graph (NetworkX DiGraph)             │
│   - Tier 0 (evidence/missing) -> Tier 1 (criterion) -> Tier 2 (verdict) │
│   - Adds SUPPORTS, DEPENDS_ON, and CONTRADICTS edges; asserts is_dag    │
└─────────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 5: Tamper-Evident SHA-256 Proof Bundle & Ledger Persistence       │
│   - Canonical JSON SHA-256 hash chained to prev_hash (atomic SQLite tx) │
│   - Rendered in Decision Inspector (Collapsed Badge or Expanded Map)    │
└─────────────────────────────────────────────────────────────────────────┘
       │  (Delayed Real-World Outcome Submitted via Outcome Simulator / API)
       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 6: Closed-Loop Attribution & Damped EWMA Calibration              │
│   - Traverses Proof Bundle -> tags 1 of 5 RootCauseCategory values      │
│   - DATA_SOURCE_ERROR -> damped EWMA weight drop capped at delta_max    │
│   - EXTERNAL_SHOCK -> 0.00 weight penalty & ignored in H_cal history    │
└─────────────────────────────────────────────────────────────────────────┘
```

### Key Backend Endpoints (`backend/app/api/routes.py`)
- `GET /api/v1/health` — Engine health, active LLM metadata badge, and chain integrity summary.
- `GET /api/v1/domains` — Lists loaded YAML domain configs (`loan_underwriting_v1.2`, `vendor_risk_v1.0`).
- `POST /api/v1/decisions` & `POST /api/v1/decisions/upload` — Evaluates JSON text payloads or multipart PDF/TXT/JSON uploads.
- `POST /api/v1/demos/{act}` — Executes built-in scenarios (`act1`, `act2`, `act3`, `act3_rerun`, `vendor_clean`, `vendor_conflict`).
- `GET /api/v1/bundles`, `GET /api/v1/bundles/{decision_id}`, `GET /api/v1/bundles/{decision_id}/export`, `GET /api/v1/bundles/verify` — Audit ledger inspection, JSON export, and full SHA-256 chain verification.
- `POST /api/v1/outcomes`, `GET /api/v1/outcomes`, `GET /api/v1/sources` — Outcome submission, root-cause attribution history, and live calibrated source trust weights.
- `POST /api/v1/demo/reset` — Resets bundles, outcomes, and source weights back to YAML baselines.

---

## AI, Model & Dataset Details

### 1. Multi-Provider LLM Gateway & Deterministic Fallback (`backend/app/llm/gateway.py`)
TrustChain AI uses a **provider-agnostic cascade** with `temperature=0.0` and strict JSON output formatting so reasoning remains reproducible and never stalls on rate limits:

| Stage | Primary Provider (Groq) | Automatic Fallback (Google Gemini) | Offline / Deterministic Fallback |
| :--- | :--- | :--- | :--- |
| **Claim Extraction** | `llama-3.1-8b-instant` (fast JSON extraction with `verbatim_quote`) | `gemini-2.5-flash` (`response_mime_type="application/json"`) | Domain YAML regex patterns (`extraction_patterns`) + `key: value` parser |
| **Tier-2 Semantic Contradiction Check** | `llama-3.3-70b-versatile` (topic-grouped contradiction detection) | `gemini-2.5-flash` | Curated positive/negative polarity term sets per topic (`employment_status`, `security_posture`) |
| **UI Status Pill** | `Groq · Llama 3.3` | `Gemini 2.5 Flash` / `Gemini Fallback` | `Offline Mode` / `Offline Fallback` |

*(Note: All model IDs are configurable via `.env` variables `GROQ_EXTRACTION_MODEL`, `GROQ_SEMANTIC_MODEL`, `GEMINI_FALLBACK_MODEL`, and `TRUSTCHAIN_OFFLINE_MODE`.)*

### 2. Mathematical Scoring & Calibration Parameters
Configured per domain in `backend/configs/*.yaml`:
- **Confidence Weights (`loan_underwriting_v1.2.yaml`):**
  - $w_{\text{coverage}} = 0.40$, $w_{\text{reliability}} = 0.48$, $w_{\text{conflict}} = 0.45$, $w_{\text{calibration}} = 0.12$
  - Risk escalation threshold $\tau_{\text{risk}} = 0.75$ (and $0.78$ for `vendor_risk_v1.0.yaml`)
  - Baseline $H_{\text{cal}} = 0.65$; unverified quote multiplier $= 0.50$
  - Critical fields (`monthly_income`, `credit_score`, `debt_to_income`, `kyc_id_proof`) are weighted `1.5×` in $S_{\text{rel}}$.
- **Conflict Severity Penalties (`auditor.py`):** `LOW: 0.20`, `MEDIUM: 0.35`, `HIGH: 0.60`, `CRITICAL: 0.85` (summed and clipped to `1.0`).
- **Damped EWMA Calibration (`calibration.py`):**
  - $\alpha = 0.25$, single-event penalty cap $\Delta_{\max} = 0.12$, floor $S_{\min} = 0.10$, ceiling $S_{\max} = 0.99$, failure target $y_{\text{obs}} = 0.0$.
  - Example in Act 3: `third_party_income_api` starts at `0.85`. Raw drop $\alpha (0.85 - 0.0) = 0.2125$ is capped at $\Delta_{\max} = 0.12$, yielding $0.85 - 0.12 = 0.73$.

### 3. Domain Schemas & Curated Evaluation Datasets
No external training dataset is required; TrustChain operates zero-shot using structured domain schemas and curated multi-source benchmark scenarios (`backend/configs/` & `backend/fixtures/demo_scenarios.py`):

- **Domain 1 — `loan_underwriting_v1.2.yaml`:**
  - **6 Required Fields:** `monthly_income` (USD), `credit_score` (FICO), `debt_to_income` (%), `employment_status`, `kyc_id_proof`, `loan_amount` (USD).
  - **5 Policy Rules:** `POL_MIN_CREDIT_SCORE` ($\ge 620 \to$ Reject), `POL_MAX_DTI` ($\le 43\% \to$ Reject), `POL_MIN_MONTHLY_INCOME` ($\ge \$2,500 \to$ Reject), `POL_KYC_VERIFIED` (`must_be_verified` $\to$ Escalate), `POL_LOAN_TO_ANNUAL_INCOME` ($\le 48\times$ monthly income $\to$ Escalate).
  - **6 Calibrated Sources (Base Trust):** `kyc_registry` (`0.96`), `bank_statement` (`0.95`), `credit_bureau` (`0.94`), `employer_letter` (`0.88`), `third_party_income_api` (`0.85`), `application_form` (`0.72`).
  - **Built-in Scenarios:** `act1` (5 aligned docs, Clean Approval), `act2` (4 docs: `$9,500` declared vs `$6,400` bank deposit + omitted `kyc_registry`), `act3` (baseline approval via `third_party_income_api`), `act3_rerun` (post-recalibration follow-up application).

- **Domain 2 — `vendor_risk_v1.0.yaml`:**
  - **5 Required Fields:** `soc2_status`, `annual_revenue` (USD), `security_incidents_12m`, `cyber_insurance_usd` (USD), `data_residency`.
  - **3 Policy Rules:** `POL_SOC2_REQUIRED` (`must_be_verified` $\to$ Escalate), `POL_MAX_INCIDENTS` ($\le 1 \to$ Reject), `POL_MIN_CYBER_INSURANCE` ($\ge \$2,000,000 \to$ Reject).
  - **4 Calibrated Sources (Base Trust):** `auditor_attestation` (`0.96`), `insurance_certificate` (`0.94`), `threat_intel_feed` (`0.89`), `vendor_questionnaire` (`0.70`).
  - **Built-in Scenarios:** `vendor_clean` (SOC 2 certified, 0 incidents, \$5M insurance) and `vendor_conflict` (questionnaire claims `0` incidents vs threat intel feed reporting `3` breaches).
