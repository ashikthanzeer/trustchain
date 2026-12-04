# DESIGN.md — TrustChain AI Design System

> **Agent & Developer Contract:** This document defines the visual language, token system, and interaction rules for **TrustChain AI**. Every screen, component, and state must adhere to these constraints. When in doubt, choose **restraint, density, and clarity** over decoration.

---

## 1. Aesthetic Direction: "Forensic Precision Dark"

TrustChain AI is an algorithmic accountability engine, not a consumer chatbot. The interface should feel like a **high-precision financial terminal crossed with a Swiss archival ledger**: calm, authoritative, and built for rapid verification under high stakes.

* **Core Feeling:** Trustworthy, clinical, fast, and unmistakable.
* **Primary Visual Signature:** Layered obsidian surfaces separated by crisp `1px` hairline borders, high-contrast off-white typography, monospace metadata, and **color used strictly as semantic signal** (never decoration).
* **Layout Philosophy:** **Exception-First UX.** Clean decisions stay collapsed and quiet; conflicts, missing evidence, and escalations command immediate visual focus.

---

## 2. The Anti-Slop Banlist (Strictly Forbidden)

To avoid the generic "vibe-coded AI startup" look, the following patterns are **explicitly banned**:

1. **No Purple/Blue/Cyan AI Gradients:** Zero glowing purple orbs, aurora hero backgrounds, or gradient text (`bg-clip-text`).
2. **No Glassmorphism:** No `backdrop-blur` frosted cards over noisy backgrounds. Glassmorphism destroys text contrast and looks dated.
3. **No Pure Black (`#000000`) or Pure White (`#FFFFFF`):** Pure black kills depth perception; pure white causes halation and eye strain on dark surfaces.
4. **No Default `Inter` Everywhere:** Do not use unstyled `Inter` for both headings and body. Use a deliberate sans + monospace pairing.
5. **No "Card Soup":** Do not wrap every metric, list, or paragraph in a rounded card with a drop shadow. Use alignment, whitespace, and `1px` hairline dividers to group content.
6. **No Decorative Emojis or Sparkle Icons (`✨`):** Use crisp, `1.5px`-stroke monochrome SVG icons (e.g., Lucide) exclusively for functional affordances.
7. **No Heavy Drop Shadows or Neon Glows:** Communicate elevation through subtle surface lightness shifts and `1px` borders, not glowing boxes.
8. **No `transition: all` or Bouncy Animations:** Never animate search, filters, or tab switches. Motion must be functional, fast, and subtle.

---

## 3. Color System (Tinted Dark Neutrals)

All neutrals carry a subtle cool-slate undertone so surfaces feel cohesive rather than flat gray. Accent and semantic colors cover **less than 5% of the viewport**.

### Surface & Border Tokens

| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--bg-canvas` | `#090A0C` | Main application background (deep obsidian) |
| `--bg-surface-1` | `#111215` | Sidebars, primary panels, inspector containers |
| `--bg-surface-2` | `#181A1F` | Raised rows, active inputs, graph nodes |
| `--bg-surface-3` | `#22252C` | Hover states, selected table rows, tooltips |
| `--border-subtle` | `#1E2028` | Structural `1px` hairlines, table dividers |
| `--border-default` | `#2B2E38` | Interactive borders, input outlines, node strokes |
| `--border-strong` | `#3F4454` | Focus rings, active node selection |

### Typography Tokens

| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--text-primary` | `#F3F4F6` | Headings, primary values, active labels (WCAG AAA) |
| `--text-secondary` | `#A1A7B3` | Body copy, descriptions, secondary metadata (WCAG AA) |
| `--text-muted` | `#6B7280` | Placeholders, timestamps, disabled states |
| `--text-inverse` | `#090A0C` | Text on light primary action buttons |

### Brand & Semantic Audit Tokens

* **Primary Action Button:** High-contrast off-white fill (`#EDEDEF`) with `#090A0C` text—clean, institutional, and zero-slop.
* **Brand Accent (Restrained Champagne Gold):** Used *sparingly* for active calibration indicators, SHA-256 Proof Chain links, and key focus highlights.

| Token | Hex | Subtle Fill (12% Alpha) | Strict Semantic Meaning |
| :--- | :--- | :--- | :--- |
| `--accent-gold` | `#D4AF37` | `rgba(212, 175, 55, 0.12)` | TrustChain hash link, recalibration event, active focus |
| `--status-verified` | `#34D399` | `rgba(52, 211, 153, 0.12)` | `APPROVE`, verified extraction, `SUPPORTS` edge |
| `--status-conflict` | `#F87171` | `rgba(248, 113, 113, 0.12)` | `REJECT`, `CONTRADICTS` edge, policy failure |
| `--status-warning` | `#FBBF24` | `rgba(251, 191, 36, 0.12)` | `ESCALATE_TO_HUMAN`, `UNVERIFIED_EXTRACTION` |
| `--status-missing` | `#94A3B8` | `rgba(148, 163, 184, 0.10)` | Missing required schema field (dashed border) |

---

## 4. Typography System

* **UI & Display Sans:** `Geist` (fallback: `Plus Jakarta Sans`, `system-ui`, `sans-serif`).
* **Technical & Data Mono:** `JetBrains Mono` (fallback: `Geist Mono`, `ui-monospace`, `monospace`).

### Type Scale & Rules

| Role | Font | Size / Line-Height | Weight | Tracking | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Page Title (H1)** | Sans | `24px` / `1.2` | `500` | `-0.025em` | Sentence case only |
| **Section Header (H2)** | Sans | `16px` / `1.3` | `500` | `-0.015em` | Clean, tight hierarchy |
| **UI Body** | Sans | `14px` / `1.5` | `400` | `0` | Never pure white; use `--text-secondary` for long prose |
| **Micro-Label / Eyebrow** | Mono | `11px` / `1.2` | `500` | `+0.08em` | `UPPERCASE`, `--text-muted` (e.g., `PROOF BUNDLE // SHA-256`) |
| **Metrics & Confidence** | Mono | `14px–28px` / `1.1` | `500` | `-0.02em` | **Mandatory `font-variant-numeric: tabular-nums`** |
| **Hashes & JSON** | Mono | `12px` / `1.5` | `400` | `0` | Truncate hashes cleanly (`0x8f4a...91c2`) with copy button |

---

## 5. Layout & Spacing Discipline

* **Base Grid:** `8px` spacing unit (`4px`, `8px`, `12px`, `16px`, `24px`, `32px`).
* **Border Radius:** Tight, industrial radii.
  * Buttons, inputs, badges: `6px`
  * Panels & Graph nodes: `8px`
  * Modals / Drawers: `10px`
  * Never use `rounded-3xl` or pill-shaped buttons for primary actions.
* **Shell Structure (Decision Inspector):**
  * **Top Bar (`48px` height):** Left: Brand wordmark (`TRUSTCHAIN // ENGINE`) + Domain Config selector (`Loan Underwriting v1.2`). Right: Active Model badge (`GROQ · LLAMA-3.3`) + `Run Demo Scenario` switcher (Act 1 / Act 2 / Act 3).
  * **Main Workspace:** Split-pane layout separated by `1px solid var(--border-subtle)`—no floating cards on a blank canvas.

---

## 6. Key Component Specifications

### A. Verified Proof Badge (Clean Decision State)
When a decision is `APPROVE` or `REJECT` with zero conflicts:
* Render a single horizontal bar (`--bg-surface-1`, `1px solid var(--border-subtle)`, `8px` radius).
* Displays: Status dot + Decision Verdict (`APPROVE`), Confidence (`92.4%` in tabular mono), `0 Conflicts`, truncated SHA-256 hash, and a quiet `Inspect Audit Trail →` ghost button.

### B. Interactive Evidence Graph (React Flow)
* **Canvas:** `--bg-canvas` (`#090A0C`) with a subtle `#1C1E26` dot grid (`20px` spacing, `1px` dots).
* **Evidence Nodes:** `--bg-surface-2` fill, `1px solid var(--border-default)`, `8px` radius, `3px` left accent bar indicating status (`--status-verified`, `--status-conflict`, `--status-warning`).
  * Top row: Monospace source tag (`BANK_STMT · W: 0.92`).
  * Middle: Extracted field & value (`Monthly Income: $6,400`).
  * Bottom: Subtle `Verified Quote ✓` or `Unverified ⚠` indicator.
* **Missing Field Nodes:** Transparent fill, `1px dashed var(--status-missing)`, muted text (`MISSING: KYC_ID_PROOF`).
* **Edges:**
  * `SUPPORTS`: `1.5px` solid `#2E5B4B` (muted emerald).
  * `CONTRADICTS`: `2px` solid `--status-conflict` (`#F87171`) with a compact monospace badge (`CONFLICT`) at the midpoint.

### C. Decomposed Confidence Meter
* Never show a lone percentage without its math.
* Render a clean horizontal segmented bar (`6px` height, `2px` radius) followed by a 4-row monospace ledger:
  * `Evidence Coverage (E_cov)` — e.g., `+36.0%`
  * `Source Reliability (S_rel)` — e.g., `+42.5%`
  * `Conflict Penalty (P_conf)` — e.g., `-24.0%` (highlighted in `--status-conflict`)
  * `Historical Calibration (H_cal)` — e.g., `+4.5%`
* Include a vertical hairline marker on the bar showing the **Escalation Threshold ($\tau_{\text{risk}}$)**.

### D. Outcome Simulator ("Inject Outcome" Drawer)
* Triggered via a secondary ghost button (`Simulate Post-Decision Outcome`).
* Allows selecting an actual outcome (e.g., `Loan Defaulted`) and post-mortem finding (e.g., `Stale Third-Party Income API` vs. `External Job Loss`).
* Upon submission, display a crisp **Attribution Diff** showing:
  1. Root Cause Tag (e.g., `DATA_SOURCE_ERROR` or `EXTERNAL_SHOCK`).
  2. Exact weight delta in tabular mono: `third_party_income_api: 0.85 → 0.73 (-0.12)`.

---

## 7. Motion & Interaction Rules

* **Instantaneous Controls:** Filters, tabs, JSON toggles, and graph panning have `0ms` transition delay.
* **Functional Transitions Only:** Use `transition: background-color 150ms ease, border-color 150ms ease, opacity 150ms ease;` for hover/focus states.
* **Recalibration Highlight:** When a source trust weight updates in Act 3, briefly flash the updated row border in `--accent-gold` (`600ms ease-out`) so judges immediately see the live mathematical update without cheesy confetti or popups.

---

## 8. Starter CSS Tokens (`globals.css`)

```css
:root {
  /* Surfaces */
  --bg-canvas: #090A0C;
  --bg-surface-1: #111215;
  --bg-surface-2: #181A1F;
  --bg-surface-3: #22252C;

  /* Borders */
  --border-subtle: #1E2028;
  --border-default: #2B2E38;
  --border-strong: #3F4454;

  /* Text */
  --text-primary: #F3F4F6;
  --text-secondary: #A1A7B3;
  --text-muted: #6B7280;
  --text-inverse: #090A0C;

  /* Brand & Semantic */
  --btn-primary-bg: #EDEDEF;
  --btn-primary-hover: #FFFFFF;
  --accent-gold: #D4AF37;
  --accent-gold-subtle: rgba(212, 175, 55, 0.12);

  --status-verified: #34D399;
  --status-verified-subtle: rgba(52, 211, 153, 0.12);
  --status-conflict: #F87171;
  --status-conflict-subtle: rgba(248, 113, 113, 0.12);
  --status-warning: #FBBF24;
  --status-warning-subtle: rgba(251, 191, 36, 0.12);
  --status-missing: #94A3B8;

  /* Typography */
  --font-sans: "Geist", "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, sans-serif;
  --font-mono: "JetBrains Mono", "Geist Mono", ui-monospace, SFMono-Regular, monospace;
}

body {
  background-color: var(--bg-canvas);
  color: var(--text-primary);
  font-family: var(--font-sans);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.tabular-nums {
  font-variant-numeric: tabular-nums;
}
```