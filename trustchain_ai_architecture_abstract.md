# TrustChain AI: Self-Auditing AI Decision Engine

## 1. Project Abstract

Modern AI systems can generate decisions at scale, but determining whether a specific decision is trustworthy remains an unsolved operational bottleneck. Existing tools split the problem into disconnected silos: observability platforms passively log LLM traces after the fact, policy engines enforce binary pass/fail rules, and explainability tools approximate feature weights without tracking external evidence or real-world outcomes.

**TrustChain AI** is a domain-agnostic, hybrid neuro-symbolic decision engine that actively audits its own reasoning *before* finalizing a decision and learns from real-world outcomes *after* deployment. Rather than outputting a black-box verdict (`APPROVE`), TrustChain AI constructs a grounded, provenance-tracked **Evidence Graph**, runs a two-tier conflict and completeness audit, enforces deterministic policy constraints, and computes a decomposable, non-LLM confidence score. Every decision emits a tamper-evident, machine-readable **Proof Bundle** (SHA-256 hash-chained JSON). When delayed real-world outcomes arrive, TrustChain AI traces mismatches backward through the Proof Bundle to attribute root-cause errors—distinguishing bad data, ignored conflicts, policy gaps, reasoning errors, and unforeseeable external shocks—and mathematically recalibrates future source reliability weights.

Anchored in high-stakes, rule-heavy workflows such as **Automated Loan Underwriting**, TrustChain AI bridges the gap between passive AI observability and closed-loop algorithmic accountability.

## 2. Unique Value & Market Gap

| Capability | Existing Solutions (LangSmith, OPA, RAGAS) | TrustChain AI | 
| ----- | ----- | ----- | 
| **Audit Timing** | Passive post-hoc logging for developers | **Active pre-decision auditing** that blocks or escalates before execution | 
| **Evidence Grounding** | Unverified LLM summaries & chain-of-thought | **Provenance-first Evidence Graph** with deterministic substring verification | 
| **Conflict & Gap Handling** | LLMs silently smooth over contradictions | **Two-tier conflict detector** + schema-driven missing-information checks | 
| **Confidence Scoring** | Uncalibrated LLM self-reporting | **Decomposed mathematical confidence** tied to graph structure & history | 
| **Post-Decision Learning** | Open-loop (ends once logged) | **Closed-loop error attribution** & damped Bayesian/EWMA recalibration | 

## 3. Hardened System Architecture

TrustChain AI separates probabilistic language tasks (extraction and synthesis) from deterministic governance (verification, conflict rules, policy enforcement, confidence math, and calibration).

```
[Raw Inputs: PDFs, APIs, DB Rows]
               │  (Local text parsing: pypdf / pdfplumber)
               ▼
┌──────────────────────────────────────────────────────────┐
│ 1. Grounded Extractor (Groq LLM + Deterministic Verifier)│
│    - Extracts typed Evidence Nodes + verbatim quotes     │
│    - Substring check flags unverified extractions        │
└──────────────────────────────────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────────────────┐
│ 2. Provenance-First Evidence Graph (DAG)                 │
│    - Nodes: claim, source_id, timestamp, trust_weight    │
│    - Edges: SUPPORTS | CONTRADICTS | DEPENDS_ON          │
└──────────────────────────────────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────────────────┐
│ 3. Two-Tier Pre-Decision Auditor                         │
│    - Tier 1: Deterministic field/numeric conflict rules  │
│    - Tier 2: Topic-grouped semantic contradiction check  │
│    - Schema completeness check (missing prerequisites)   │
└──────────────────────────────────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────────────────┐
│ 4. Policy-Constrained Decision & Confidence Engine       │
│    - Deterministic Policy Engine (hard rule overrides)   │
│    - Composite Confidence Formula + Escalation Gate      │
└──────────────────────────────────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────────────────┐
│ 5. Tamper-Evident Audit Trail (SHA-256 Proof Bundle)     │
│    - Versioned JSON trace + hash link to prior decision  │
└──────────────────────────────────────────────────────────┘
               │
               ▼  (Delayed Real-World Outcome Arrives)
┌──────────────────────────────────────────────────────────┐
│ 6. Closed-Loop Error Attribution & Damped Calibration    │
│    - Backward trace over Proof Bundle                    │
│    - Root-cause tagging (incl. EXTERNAL_SHOCK)           │
│    - Damped EWMA / Bayesian update to source trust       │
└──────────────────────────────────────────────────────────┘

```

### Layer-by-Layer Technical Specification

#### Layer 1: Grounded Evidence Ingestion (Solving the Extraction Bottleneck)

* **Problem Addressed:** Prevents "audited garbage," where deterministic rules evaluate a hallucinated number extracted by an LLM.

* **Mechanism:** Raw documents (PDFs/text) are parsed locally (`pypdf` / `pdfplumber`) and passed to the fast Groq inference layer. Every extracted `EvidenceNode` must conform to a strict Pydantic schema containing `field_name`, `normalized_value`, `source_id`, `timestamp`, and a mandatory `verbatim_quote`.

* **Deterministic Guard:** Before a node enters the graph, a deterministic substring/regex verifier checks that `verbatim_quote` exists in the raw source text. Failed checks are tagged `UNVERIFIED_EXTRACTION`, lowering node reliability and triggering an audit warning.

#### Layer 2: Provenance-First Evidence Graph

* **Structure:** A Directed Acyclic Graph (DAG) stored in `NetworkX` / PostgreSQL JSONB.

* **Nodes:** Typed claims linked to their source provenance and current calibrated `source_trust_weight`.

* **Edges:** Explicit relational edges (`SUPPORTS`, `CONTRADICTS`, `DEPENDS_ON`) connecting evidence to intermediate inferences and final decision criteria.

#### Layer 3: Two-Tier Pre-Decision Auditor (Solving Brittle Conflict Detection)

* **Tier 1 — Deterministic Field Checks:** Automatically compares normalized schema fields across sources (e.g., `bank_statement.monthly_income` vs. `application.declared_income`) using tolerance thresholds.

* **Tier 2 — Targeted Semantic Checks:** Groups unstructured claims by topic/entity (e.g., `employment_status`) and runs a single batched semantic contradiction check per topic via Groq, avoiding $O(n^2)$ latency while catching semantic clashes.

* **Missing Information Detector:** Compares populated graph nodes against the domain's **Decision Schema** to calculate an explicit `evidence_coverage` score and list missing mandatory fields.

#### Layer 4: Policy-Constrained Decision Engine & Confidence Mechanism

* **Deterministic Policy Override:** Hard compliance rules (defined in a swappable JSON/YAML config) execute deterministically against verified graph facts. A failed hard policy automatically overrides LLM reasoning to `REJECT` or `ESCALATE_TO_HUMAN`.

* **Decomposed Confidence Score:** Confidence is computed transparently from structural graph signals rather than LLM self-estimation:
  

  $$
  C = \text{clip}\Big(w_1 \cdot E_{\text{cov}} + w_2 \cdot S_{\text{rel}} - w_3 \cdot P_{\text{conf}} + w_4 \cdot H_{\text{cal}},\ 0,\ 1\Big)
  $$

  
  Where:

  * $E_{\text{cov}}$ = Evidence Coverage (ratio of required schema fields verified)

  * $S_{\text{rel}}$ = Weighted average of calibrated source trust scores

  * $P_{\text{conf}}$ = Conflict Penalty (scaled by severity and count of `CONTRADICTS` edges)

  * $H_{\text{cal}}$ = Historical calibration adjustment for the decision profile

* **Escalation Gate:** Any decision with $C < \tau_{\text{risk}}$ (configurable risk threshold) or unresolved critical conflicts automatically routes to `ESCALATE_TO_HUMAN`.

#### Layer 5: Tamper-Evident Audit Trail (Proof Bundle)

* Every execution emits a self-contained, machine-readable JSON **Proof Bundle** capturing: input hashes, active policy version, serialized Evidence Graph, conflict/gap report, confidence breakdown, and final decision.

* Each bundle is hashed with `SHA-256` alongside the previous decision's hash (`prev_hash`), creating a lightweight, tamper-evident **TrustChain**.

#### Layer 6: Closed-Loop Error Attribution & Damped Calibration

* **Root-Cause Attribution:** When `actual_outcome` contradicts `predicted_outcome`, the engine walks backward through the saved Proof Bundle and classifies the failure into one of five categories:

  1. `DATA_SOURCE_ERROR`: Post-mortem facts directly contradict a specific claim made by a source at decision time.

  2. `CONFLICT_MISHANDLING`: A flagged contradiction was under-penalized.

  3. `POLICY_GAP`: All facts and reasoning were valid, but the policy threshold was too permissive.

  4. `REASONING_FAILURE`: Valid evidence led to an invalid synthesis.

  5. `EXTERNAL_SHOCK`: Outcome failed due to an unforeseeable post-decision event (e.g., sudden job loss). **No source trust weight is penalized**, preventing calibration corruption.

* **Damped Calibration (Solving Cold-Start Volatility):** When `DATA_SOURCE_ERROR` is confirmed, the offending source's reliability weight $S_t$ is updated using a damped Exponentially Weighted Moving Average (EWMA) with a capped single-event penalty $\Delta_{\max}$:
  

  $$
  S_{t+1} = \max\Big(S_{\min},\ S_t - \min\big(\alpha (S_t - y_{\text{obs}}),\ \Delta_{\max}\big)\Big)
  $$

  
  This ensures a single bad outcome visibly lowers future confidence on similar cases without causing wild weight swings or alert fatigue.

## 4. Exception-First User Experience (UX)

To prevent operational overload in real-world workflows, the **Decision Inspector** dashboard follows an **Exception-First** design:

* **Clean Decisions (`APPROVE` / `REJECT`):** Collapsed into a compact **Verified Proof Badge** displaying the decision, composite confidence score, `0 Conflicts`, and the truncated SHA-256 hash (expandable on demand).

* **Escalated Decisions (`ESCALATE_TO_HUMAN`):** Automatically expands into three synchronized panels:

  1. **Interactive Evidence Graph:** Color-coded nodes (Green = verified/supporting, Red = conflicting, Amber = unverified extraction, Dashed Gray = missing required field).

  2. **Decomposed Confidence Meter:** Visual breakdown showing exactly how coverage, source trust, and conflict penalties produced the final score.

  3. **Outcome Simulator ("Inject Outcome"):** Allows reviewers or evaluators to feed in a delayed real-world outcome, immediately triggering root-cause attribution and live source-weight recalibration.

## 5. Scalability & 3-Act Hackathon Demo Plan

### Domain-Agnostic Feasibility

All domain logic—required evidence fields, conflict tolerance rules, and hard policy constraints—lives in a swappable JSON/YAML **Domain Config**. Moving from **Loan Underwriting** to **Insurance Claim Triage** or **Vendor Risk Approval** requires swapping the config file, not rewriting the core engine.

### 3-Act Live Demo Flow (Anchor Domain: Loan Underwriting)

1. **Act 1 — Clean Approval:** All documents align, verbatim extraction checks pass, policy rules succeed, confidence hits `92%` → `APPROVE` rendered as a clean Verified Proof Badge with a downloadable SHA-256 Proof Bundle.

2. **Act 2 — Conflict & Missing Info:** Applicant's self-reported salary contradicts the uploaded bank statement, and a mandatory KYC document is missing → Tier-1 detector flags the red `CONTRADICTS` edge, coverage drops, confidence falls below threshold → Auto-expands to `ESCALATE_TO_HUMAN`.

3. **Act 3 — Closed-Loop Outcome Learning:** Inject a negative post-decision outcome (`Loan Defaulted` + post-mortem verification showing an unverified third-party income API was stale) → Engine attributes `DATA_SOURCE_ERROR`, applies the damped penalty to that source's trust weight, and re-runs a similar application to demonstrate a visibly lower, better-calibrated confidence score.

## 6. Lean Implementation Stack

* **Backend & Orchestration:** Python, FastAPI, Pydantic (strict structured outputs), `pypdf` / `pdfplumber` (local document text parsing)

* **Evidence Graph & Storage:** NetworkX (graph traversal/serialization) + SQLite / PostgreSQL (JSONB Proof Bundles & calibration state)

* **LLM Layer (Provider-Agnostic):**
  * **Primary:** **Groq API** (OpenAI-compatible SDK) for sub-second multi-step inference—using a lightweight model (e.g., `llama-3.1-8b-instant`) for fast structured JSON extraction and a stronger model (e.g., `llama-3.3-70b-versatile`) for Tier-2 topic-grouped semantic conflict checks.
  * **Fallback:** Automatic fallback to **Gemini API** if Groq hits free-tier TPM rate limits during live demos.

* **Frontend Dashboard:** React / Next.js + React Flow (interactive Evidence Graph) + Tailwind CSS