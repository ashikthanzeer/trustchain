# TrustChain AI — Production Demo Video Script

**Target Duration:** ~3 minutes 30 seconds (with optional 2-minute rapid cut notes)  
**Target Interface:** Production TrustChain Decision Inspector (deployed on Vercel, backed by FastAPI + PostgreSQL on NeonDB/Supabase/Aiven)  
**Goal:** Showcase every layer of TrustChain AI in live production execution—using real multi-source evaluations, PDF/text uploads, and post-decision outcome attribution—while directly hitting all six judging criteria (**Technical Implementation 25%**, **Innovation & Originality 20%**, **Problem Solving & Impact 20%**, **User Experience 15%**, **Scalability & Feasibility 10%**, **Presentation & Demonstration 10%**).

---

## Pre-Recording Setup Checklist

1. **Production Deployment Ready:**
   - Frontend deployed on **Vercel** (`NEXT_PUBLIC_API_URL` pointing to your FastAPI backend).
   - Backend connected to **PostgreSQL** (NeonDB / Supabase / Aiven) with `CORS_ORIGINS` set to your Vercel URL and `GROQ_API_KEY` (+ optional `GEMINI_API_KEY` fallback) configured so the Top Bar status pill shows **`Groq · Llama 3.3`** (green dot).
2. **Browser Window:**
   - Open your deployed Vercel URL at `1920×1080` (100% zoom, dark OS theme, bookmarks bar hidden).
   - Keep the left **Decision Ledger** sidebar open.
3. **Prepare Recording Materials (from Appendix A below):**
   - Have 4 small `.txt` or `.pdf` files ready on your desktop (or in a scratchpad to paste into **`New Case`**):
     1. **Case 1 (Clean Loan Approval):** Aligned bank statement, credit bureau, KYC registry, employer letter, and loan application.
     2. **Case 2 (Income Conflict & Missing KYC):** Bank statement (`$6,400`) vs. loan application (`$9,500`), credit bureau, employer letter (KYC omitted).
     3. **Case 3 (Third-Party API Loan + Re-Run):** Loan relying on `3P_INCOME_API` (`$7,500`), followed by a similar application (`$7,400`) after recalibration.
     4. **Case 4 (Vendor Risk Conflict):** Vendor questionnaire claiming `0` breaches vs. Threat Intel Feed reporting `3` incidents.
   - *Recording Tip:* To keep the video fast and crisp, you can either pre-seed **Case 1** right before hitting record (so the screen opens on a verified approval) or start on the clean **Ready for Evaluation** empty state and submit Case 1 live via **`New Case`**.

---

## Judging Criteria Coverage Map

| Criterion (Weight) | Where It Is Demonstrated in the Video |
| :--- | :--- |
| **Technical Implementation (25%)** | Scene 1 (verbatim quote grounding & SHA-256 chaining), Scene 2 (Tier-1 conflict rules, missing schema fields, decomposed confidence formula), Scene 3 (backward Proof Bundle traversal & damped EWMA update), Scene 4 (Postgres advisory-locked chain & provider-agnostic LLM fallback) |
| **Innovation & Originality (20%)** | Scene 0 & 2 (active pre-decision auditing vs. passive post-hoc logging), Scene 3 (`EXTERNAL_SHOCK` zero-penalty protection vs. `DATA_SOURCE_ERROR`) |
| **Problem Solving & Impact (20%)** | Scene 0 (preventing "audited garbage" & silent LLM smoothing), Scene 2 (catching `$9,500` vs `$6,400` income fraud + missing KYC), Scene 3 (stopping stale API trust drift) |
| **User Experience (15%)** | Scene 1 (Exception-First collapsed `Verified Proof Summary`), Scene 2 (auto-expanded 2-column `EVIDENCE MAP`, `Issues Only` filter, click-to-inspect quote strip, `Show formula` toggle), Scene 3 (gold recalibration flash & clean outcome drawer) |
| **Scalability & Feasibility (10%)** | Scene 4 (live swap to `Vendor Risk Approval v1.0` YAML config without code changes, real PDF/TXT/JSON upload via `New Case`, cloud PostgreSQL + Vercel production architecture) |
| **Presentation & Demonstration (10%)** | Tight end-to-end production workflow using real inputs, zero mock buttons, crisp pacing, and clean `↑` / `↓` ledger navigation |

---

## Scene-by-Scene Script

### Scene 0 — The Hook & Problem Statement (0:00 – 0:25)
*Criteria Focus: Problem Solving & Impact (20%), Innovation & Originality (20%)*

| Visual / Screen Action | Narration (Voiceover) |
| :--- | :--- |
| **Start on the live Decision Inspector** (`TRUSTCHAIN // ENGINE` Top Bar, `Workflow: Loan Underwriting v1.2`, **`Groq · Llama 3.3`** status pill, and **`New Case`** button). | "Enterprise AI can make thousands of decisions a minute—but when an AI approves a bad loan or passes a risky vendor, existing tools only log traces *after* the damage is done. Worse, LLMs silently smooth over conflicting documents and invent confident percentages out of thin air." |
| Briefly highlight the **Decision Ledger** sidebar and **`Audit Chain Verified`** footer. | "Meet **TrustChain AI**—a domain-agnostic, self-auditing neuro-symbolic decision engine. Instead of passive post-hoc logging, TrustChain audits its own evidence *before* finalizing a decision, seals every verdict in a SHA-256 hash-chained Proof Bundle, and learns from real-world outcomes afterward." |

---

### Scene 1 — Clean Approval: Exception-First UX & Cryptographic Proof (0:25 – 1:05)
*Criteria Focus: User Experience (15%), Technical Implementation (25%)*

| Visual / Screen Action | Narration (Voiceover) |
| :--- | :--- |
| Click **`New Case`** (or show **Case 1 — Loan Application #1042** freshly evaluated via **`Upload PDF / Files`** or **`Text / JSON Evidence`**). Show the resulting collapsed **`Verified Proof Summary`** (`Approved` pill, `Required Documents: 6 / 6`, `~92% Trust Score`, `Tamper-Evident Proof: 0x...`, `All 5 compliance rules passed`). | "Our production interface follows an **Exception-First** design. When we evaluate a clean loan application—five aligned source documents including bank statement, credit bureau, KYC registry, employer letter, and application form—every extracted number is deterministically verified against an exact substring in the raw document. With zero conflicts and all five compliance policies passing, TrustChain stays quiet: a compact **Verified Proof Summary** and a downloadable SHA-256 Proof Bundle." |
| Hover over **`Download Proof`** in the banner and point to the bottom-left sidebar footer (**`Audit Chain Verified · 1 proofs linked`**). | "In the sidebar footer, every Proof Bundle is canonically serialized and SHA-256 hash-chained to the previous decision inside PostgreSQL—forming a tamper-evident audit ledger." |

---

### Scene 2 — Conflict & Missing Info: Pre-Decision Auditing & Math (1:05 – 2:00)
*Criteria Focus: Technical Implementation (25%), Problem Solving & Impact (20%), User Experience (15%)*

| Visual / Screen Action | Narration (Voiceover) |
| :--- | :--- |
| Click **`New Case`**, upload/paste **Case 2 (Loan Application #2087)** where declared income (`$9,500`) contradicts the bank statement (`$6,400`) and KYC proof is omitted, and click **`Run Self-Auditing Evaluation`**. Watch the workspace **automatically expand** into **`Needs Human Review`** (`ESCALATE_TO_HUMAN`). | "Now let's submit an application with real risk: the applicant declared `$9,500` monthly income while their bank statement shows `$6,400`—and mandatory KYC identity proof is missing. TrustChain immediately auto-expands and blocks auto-approval, routing the case to **Needs Human Review**." |
| Gesture across the **2-column `EVIDENCE MAP`** on the left: point to the top two red-accented cards (`Monthly Income: $9,500` and `Monthly Income: $6,400`) linked by the red **`CONFLICT`** C-arc, and the dashed card (`Missing: KYC ID Proof`). | "On the left is our interactive **Evidence Map** backed by a NetworkX DAG. Issues automatically float to the top: a red **CONFLICT** arc links the two contradicting income claims caught by our Tier-1 tolerance rules, alongside a dashed missing-evidence node for KYC ID Proof." |
| Click **`Issues Only (3)`** in the Evidence Map header, then **`All Claims`**, then click the **`Monthly Income: $6,400`** card to populate the bottom provenance strip. | "Reviewers can filter to **Issues Only** in one click, or click any node to inspect the exact **verbatim quote** verified inside the raw source text—eliminating 'audited garbage' from hallucinated LLM extractions." |
| Move to the right rail: **Trust Score Breakdown**. Click **`Show formula`** to reveal `C = clip(w1·E_cov + w2·S_rel − w3·P_conf + w4·H_cal, 0, 1)`. Briefly click through **`Checks`** and **`Proof & JSON`** (`prev_hash → bundle_hash`). | "On the right, TrustChain never shows an uncalibrated LLM percentage. Confidence is mathematically decomposed into **Document Completeness**, **Source Trust**, **Conflict Penalty**, and **Past Accuracy**—visibly dropping below the **75% Approval Minimum** hairline. Every policy check and hash link is sealed in the JSON Proof Bundle." |

---

### Scene 3 — Closed-Loop Attribution & Damped EWMA Recalibration (2:00 – 3:00)
*Criteria Focus: Innovation & Originality (20%), Technical Implementation (25%)*

| Visual / Screen Action | Narration (Voiceover) |
| :--- | :--- |
| Evaluate **Case 3A (Loan Application #3011)** relying on `3P_INCOME_API` (`Verified Monthly Income: $7,500`, 85% starting trust), which approves cleanly. Click **`Record Outcome`** in the top verdict banner. | "Now for our core differentiator—**closed-loop accountability**. Suppose a loan is approved relying on a **Third-Party Income API** weighted at **85% trust**, and months later the loan defaults." |
| In the **Record Post-Decision Outcome** drawer: keep **`LOAN_DEFAULTED`**, click **`+ Add Fact`**, select **`Monthly Income`**, enter **`3800`** (with note `"Post-mortem audit found stale API data"`), and click **`Record Outcome & Trace Root Cause`**. | "We record `LOAN_DEFAULTED` along with the post-mortem verified income of `$3,800`. TrustChain traverses backward through the saved Proof Bundle, pinpoints `third_party_income_api`, and attributes **`DATA_SOURCE_ERROR`**." |
| Point to the gold **`SOURCE TRUST RECALIBRATED`** box (`third_party_income_api: 0.85 → 0.73 (-0.12)` and the `-0.12` cap note). Close the drawer (`Esc`) and click **`Evaluate New Case →`** in the gold **`TRUST UPDATED`** banner. | "It applies a **damped EWMA update**, lowering that API's trust from **85% to 73%**—capped at `-0.12` per event to prevent volatility." |
| Submit **Case 3B (Loan Application #3049)** using `3P_INCOME_API`, open **`Inspect Details`**, point to **`73% trust`** on the API node and **`Source Trust`** tab showing `-0.12 calibrated`. | "When the next similar application arrives, the Evidence Map immediately reflects the updated **73% trust** weight and lowers the Trust Score automatically." |
| *(Quick 8-second bonus proof)* Click **`Record Outcome`** on Case 1, select **`LOAN_DEFAULTED`**, check **`Unforeseeable External Shock`**, type `"Sudden employer layoff"`, and submit—highlighting **`EXTERNAL_SHOCK`** and **`All source trust weights preserved (0.00 change)`**. | "And if a default stems from an unforeseeable post-decision event like a sudden layoff, checking **External Shock** attributes **`EXTERNAL_SHOCK`** with **zero penalty** to data sources—protecting calibration integrity." |

---

### Scene 4 — Domain-Agnostic Scalability & Production Architecture (3:00 – 3:30)
*Criteria Focus: Scalability & Feasibility (10%), Presentation & Demonstration (10%)*

| Visual / Screen Action | Narration (Voiceover) |
| :--- | :--- |
| In the Top Bar **`Workflow`** dropdown, switch to **`Vendor Risk Approval v1.0`**. Click **`New Case`**, submit **Case 4 (Vendor Security Review)** where the vendor questionnaire claims `0` security incidents while the Threat Intel Feed reports `3` breaches. | "Finally, TrustChain isn't hardcoded for loans. Switching the Top Bar workflow to **Vendor Risk Approval v1.0** loads a completely different YAML schema—different fields, tolerances, and compliance rules—on the exact same engine. Immediately, it catches a vendor questionnaire claiming `0` security incidents contradicting a Threat Intel Feed reporting `3` breaches." |
| Click the **`RefreshCw`** icon next to **`Audit Chain Verified`** in the sidebar footer to re-verify all linked proofs. | "Deployed on Vercel with a cloud PostgreSQL audit ledger, local `pypdf` ingestion, and automatic Groq-to-Gemini-to-deterministic fallback, **TrustChain AI** delivers self-auditing decisions you can prove. Thank you." |

---

## Optional 2-Minute Condensed Cut

1. **0:00 – 0:15:** Hook on live Vercel app + collapsed **Case 1** Verified Proof Summary.
2. **0:15 – 0:55:** Submit **Case 2** via **`New Case`** → Show auto-expanded **`Needs Human Review`**, red `CONFLICT` arc (`$9,500` vs `$6,400`), dashed `Missing: KYC ID Proof`, click node for verbatim quote, click **`Show formula`**.
3. **0:55 – 1:35:** On **Case 3A**, click **`Record Outcome`** → Add post-mortem fact `Monthly Income = 3800` → Show `DATA_SOURCE_ERROR` (`0.85 → 0.73 (-0.12)`) → Mention **`EXTERNAL_SHOCK`** zero-penalty protection → Show updated `73% trust` in **`Source Trust`** tab.
4. **1:35 – 2:00:** Switch **`Workflow`** to **`Vendor Risk Approval v1.0`** → Submit **Case 4** breach contradiction → Click **`Audit Chain Verified`** refresh → Close.

---

## Appendix A — Ready-to-Use Case Payloads for Live Recording

Use these realistic text snippets inside **`New Case → Text / JSON Evidence`** (or save them as `.txt`/`.pdf` files for **`Upload PDF / Files`**):

### Case 1 — Clean Loan Approval (`Loan Underwriting v1.2`)
- **`BANK_STMT`**: `Net Monthly Payroll Deposit: $6,400.00`
- **`CREDIT_BUREAU`**: `FICO 8 Score: 748` / `Debt-to-Income Ratio: 24.5%`
- **`KYC_REGISTRY`**: `KYC Verification: VERIFIED_PASSPORT_MATCH`
- **`EMPLOYER_LTR`**: `Employment Status: Full-time permanent employee (4.2 years tenure)`
- **`APP_FORM`**: `Requested Loan Amount: $18,000` / `Monthly Declared Income: $6,400`

### Case 2 — Income Conflict & Missing KYC (`Loan Underwriting v1.2`)
- **`BANK_STMT`**: `Net Monthly Payroll Deposit: $6,400.00`
- **`APP_FORM`**: `Monthly Declared Income: $9,500.00` / `Requested Loan Amount: $24,000`
- **`CREDIT_BUREAU`**: `Credit Score: 712` / `Debt-to-Income Ratio: 29.0%`
- **`EMPLOYER_LTR`**: `Employment Status: Full-time salaried operations lead`
*(Omit `KYC_REGISTRY` to trigger `Missing: KYC ID Proof`.)*

### Case 3A / 3B — Third-Party Income API & Recalibrated Follow-Up (`Loan Underwriting v1.2`)
- **`3P_INCOME_API`**: `Verified Monthly Income: $7,500.00` / `Employment Status: Verified Active Full-Time` *(Case 3B: `$7,400.00`)*
- **`CREDIT_BUREAU`**: `Credit Score: 705` / `Debt-to-Income Ratio: 31.0%`
- **`KYC_REGISTRY`**: `KYC Verification: VERIFIED_DRIVERS_LICENSE`
- **`APP_FORM`**: `Requested Loan Amount: $22,000`

### Case 4 — Vendor Breach Contradiction (`Vendor Risk Approval v1.0`)
- **`SOC2_AUDITOR`**: `SOC 2 Type II Status: CERTIFIED_UNQUALIFIED` / `Data Residency Region: US-WEST`
- **`INS_CERT`**: `Cyber Insurance Coverage: $3,000,000`
- **`THREAT_INTEL`**: `Security Incidents (12m): 3`
- **`VENDOR_SIG`**: `Security Incidents (12m): 0` / `Annual Revenue: $18,000,000`
