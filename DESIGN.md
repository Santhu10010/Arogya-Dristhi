# Arogya Dristhi — UI Design System

**Authority:** This document is the binding UI specification for Arogya Dristhi. Read it with [PRD.md](PRD.md); the PRD defines product behavior and this file defines its visual and interaction design. If a UI detail is not specified here, use the existing tokens and patterns below. Do not introduce additional colors, font families, type styles, or one-off component treatments.

**Product context:** Plain-language health-awareness prototype for everyday people, with optional technical documentation for academic evaluators. It is educational, not diagnostic. Cardiovascular, diabetes, and lifestyle are separate modules. No combined health score. Each active module exposes its target, supported cohort, calibrated vs. uncalibrated output contract, feature explanations, and documented limitations independently.

## 1. Brand feel

Arogya Dristhi should feel:

- **Calm and trustworthy:** composed, spacious interfaces that avoid alarmist or clinical-authority cues.
- **Clear and evidence-led:** labels, units, model status, limitations, and data provenance are visible and written in plain language.
- **Approachable and capable:** easy for an individual to use, with deeper model and evaluation detail available to academic evaluators.

## 2. Design principles

1. **Clarity before persuasion.** Show what a model estimates, what inputs it used, and what it cannot establish. Never present model output as a diagnosis or treatment instruction.
2. **Evidence is part of the interface.** Give every active module a visible status and a direct path to its target, dataset, evaluation, and limitations. Distinguish a score from a calibrated probability.
3. **One consistent system, separate models.** Keep the same navigation and interaction patterns across domains while labeling each module and its evidence independently. Never imply a shared score or interchangeable inputs.

## 3. Foundations

### 3.1 Color tokens

Use only the tokens listed in this section (Stitch Light tonal palette + Stitch Black & Neutral Grey dark palette). Do not add arbitrary hues, domain-specific skins, or unverified chart colors. The same semantic token must keep the same meaning in both themes.

| Token | Light mode | Dark mode (Black & Neutral Grey) | Use |
|---|---|---|---|
| Primary | `#00524E` | `#5CC7BA` | Main actions, active navigation, links, focus rings, primary chart series |
| Primary Container | `#176B67` | `#4DB3A7` | Hover fill for primary actions |
| On Primary | `#FFFFFF` | `#070F13` | Contrasting text/icons inside Primary buttons and active badges |
| Secondary | `#4E6073` | `#D4D4D8` | Supporting actions, secondary emphasis, negative/lower-score series |
| Background | `#F3FAFF` | `#000000` | App canvas and page background |
| Surface | `#FFFFFF` | `#121215` | Primary cards, inputs, dialogs |
| Surface Low | `#E8F6FE` | `#09090B` | Secondary analytical strips, attribute tables, footers |
| Surface Container | `#E2F0F8` | `#161618` | Nested structured blocks, tab containers, metric boxes |
| Surface High | `#DCEAF2` | `#1C1C20` | Header safety strip, subtle active tab plates, divider bands |
| Text | `#101D23` | `#F4F4F5` | Primary text, headings, values |
| Muted Text | `#3F4948` | `#A1A1AA` | Helper text, subtitles, table captions |
| Success | `#00533A` | `#4ADE80` | Confirmed, calibrated, complete, valid states |
| Warning | `#8A5A00` | `#F2C46D` | Caution, non-diagnostic notice, in-progress/review states |
| Error | `#BA1A1A` | `#FF7B86` | Invalid input, blocking errors, destructive confirmation |

**Application rules:**

- Body text uses `Text` on `Background` or `Surface`. Muted supporting copy uses `Muted Text` (maintaining >= 4.5:1 WCAG AA contrast).
- Buttons use `Primary` background with `On Primary` label; hover transitions to `Primary Container`. Secondary buttons use `Surface` / `Surface Container` with 1 px hairline border.
- Alert panels use a 4 px leading border in the semantic status token (`Primary`, `Success`, `Warning`, or `Error`), a subtle matching 10% tint background, `Text` body, and a semantic icon.
- Borders and separators use `rgba(16, 29, 35, 0.14)` (light mode) and `#27272A` / `rgba(244, 244, 245, 0.16)` (dark mode).
- Shadows remain clean and uncolored (`0 1px 3px rgba(16, 29, 35, 0.08)` in light mode, `0 1px 3px rgba(0, 0, 0, 0.45)` in dark mode). No glowing/neon shadows or pulsing decorative dots.
- Charts use `Primary`, `Secondary`, `Success`, `Warning`, and `Error` only, paired with direct labels and numeric readouts so meaning is never color-only.

### 3.2 Typography

Use the following system font stacks only; do not load remote Google Fonts CDN stylesheets or third-party CSS frameworks at runtime:

- **UI and body:** `Inter, "Segoe UI", Arial, sans-serif` (local/system stack).
- **Numbers/data:** `Inter, "Segoe UI", Arial, sans-serif` with `font-variant-numeric: tabular-nums`.
- **Code/technical identifiers:** `ui-monospace, "Cascadia Code", Consolas, monospace`, strictly for model versions, feature keys, SHA-256 digests, and table values.

| Style | Size | Weight | Line height | Use |
|---|---:|---:|---:|---|
| Display | 36 px / 2.25 rem | 700 | 1.15 | Home page title, primary score hero |
| H1 | 30 px / 1.875 rem | 700 | 1.2 | Primary page heading |
| H2 | 24 px / 1.5 rem | 600–700 | 1.25 | Page section heading |
| H3 | 20 px / 1.25 rem | 600 | 1.3 | Card or subsection heading |
| H4 | 18 px / 1.125 rem | 600 | 1.35 | Compact subsection heading |
| Body large | 18 px / 1.125 rem | 400 | 1.55 | Introductory text and key notices |
| Body | 16 px / 1 rem | 400 | 1.5 | Default copy, controls, table cells |
| Body strong | 16 px / 1 rem | 600 | 1.5 | Emphasis, labels in summaries |
| Small | 14 px / 0.875 rem | 400–500 | 1.45 | Helper text, captions, form hints, tables |
| Micro | 12 px / 0.75 rem | 600 | 1.4 | Status badges and compact metadata labels only |

Do not use text below 12 px. Keep paragraph measure comfortable (~65–75 ch). Avoid decorative pulsing dots next to headings or badges.

### 3.3 Spacing, sizing, shape, elevation

- **Spacing scale:** 4, 8, 12, 16, 20, 24, 32, 40, 48, 64 px. Default content gap is 24 px; compact form-field gap is 16 px; related label/help text gap is 4 px.
- **Control heights:** compact header/tab controls >= 36–40 px (mobile menu / interactive targets >= 44 × 44 px), standard inputs/buttons 44 px, primary hero CTAs 44–48 px.
- **Border radius:** 6–8 px for inputs, table sub-cards, and compact controls; 10–12 px for cards and buttons; 16 px for hero panels and modal dialogs; 999 px for status badges and theme segmented pills.
- **Borders & elevation:** 1 px hairline border (`var(--ad-border)`) by default; tonal surface stepping (`Surface` on `Background`, `Surface Low` / `Surface Container` for grouped attribute panels) with subtle Level 1 hover elevation on interactive cards and Level 2 shadow on modals.

### 3.4 Responsive breakpoints

| Name | Width | Layout behavior |
|---|---:|---|
| Small | 0–599 px | Single column; compact sticky header with 44 px menu toggle; mobile nav drawer; stacked form/chart rows |
| Medium | 600–1023 px | Two-column domain cards and metric grids; 1-column workflow/evidence split |
| Large / Wide | 1024 px and above | Desktop 1440 px max content container; single-row header; 12-column gateway/workflow/registry grids (`7/5` auth, `8/4` estimation/evidence, `5/7` result summary + SHAP chart, `3-col` domain cards) |

At all sizes, preserve logical reading order. Never hide critical warnings, limitations, labels, or result context to fit a viewport.

## 4. Iconography and data visualization

- Use one consistent line-icon family already installed in the app (`lucide-react`); do not mix external icon fonts.
- Decorative icons use `aria-hidden="true"`. Meaningful icons always pair with visible text labels or `aria-label`.
- Charts use the approved palette only (`Primary`, `Secondary`, `Success`, `Warning`, `Error`), label axes/units clearly, display tabular values, and include plain-language summaries or expandable tables.
- Inline SVG visualizations (such as cohort ROC sparklines and score cutoff gauges) use deterministic geometries derived from documented evaluation values and semantic CSS variables—no fabricated telemetry or causal claims.

## 5. Shared application shell and page layouts

### 5.1 Navigation / shell

- **Top non-diagnostic strip:** Compact static notice (`Surface High`) stating `HEALTH-AWARENESS INFORMATION · NOT A DIAGNOSIS — LOCAL IN-MEMORY EVALUATION` without animated dots or fake telemetry strings.
- **Desktop header:** 64 px height, sticky top, `Surface` fill with hairline bottom border: wordmark + `/assets/logo_navbar.png` on the left, single-line navigation links (`Home`, `Cardiovascular`, `Diabetes`, `Lifestyle`, `About This Model`) centered, theme segmented toggle (`Light` / `Dark`) + user identity + `Sign out` on the right.
- **Small screens:** Compact 56 px header with wordmark, theme toggle, and 44 px keyboard-operable menu drawer.
- **Persistent footer:** Three-column academic footer (`Surface Low`) containing the educational disclaimer & local session privacy note, module shortcuts, and documentation links (all active interactive routes, zero dead links).

### 5.2 Screen: Intro & Authentication Gateway

- **Intro screen:** Full-viewport canvas with centered `Surface` emblem showcase (`/assets/logo_symbol.png`), `Arogya Dristhi` heading, non-diagnostic purpose summary, three concise pillar notes, and `Continue to Arogya Dristhi` CTA.
- **Auth screen:** 12-column layout (`7` cols sign-in gateway card with Email, Password + show/hide toggle, error alert banner, and loading state; `5` cols `Data Isolation Protocol` and `Educational Scope & Model Limits` cards). Uses real Supabase Auth or local in-memory mode only—never fake SSO providers.

### 5.3 Screen: Home / Domain Selection

- **Hero banner:** `Surface` panel with `Arogya Dristhi` title, plain-language summary, and non-diagnostic `Warning` banner.
- **Cohort Analytical Ribbon:** Compact responsive stat strip (`Active Modules`, `Cardiovascular N=303`, `Diabetes N=6,002`, `Lifestyle N=8,150`, `Privacy: In-Session Memory`).
- **Three-Column Domain Cards (`Cardiovascular`, `Diabetes`, `Lifestyle`):** Each card includes a visual `Surface Low` header with measured `ROC-AUC` + inline ROC sparkline SVG, explicit status badge (`Active & Available` or `In Progress` if gated), target summary, 4-row attribute matrix (`Cohort`, `Features`, `Output Calibration`, `Explainability`), and single full-width action button. Never combine domain outputs into a single score.
- **Transparency Banner & Open-Science Links:** 3-card quick-link row routing directly to each module's evidence documentation in `About This Model`.

### 5.4 Screen: Estimation Workflow & Explanations (Cardiovascular, Diabetes, Lifestyle)

- **Context & Switcher Bar:** Breadcrumb to Home, domain title + icon, active model version (`v1.0.0` / `v2.0.0`) + calibration status, and quick module switcher tabs.
- **3-Step Progress Strip:** `1. Enter or upload values → 2. Review values → 3. View score & explanation`, with `Enter manually` / `Upload a supported report` mode tabs on Step 1.
- **Step 1 (8/4 grid):** 8-column manual form (with units, accepted ranges, inline validation) OR structured CSV/JSON dropzone + candidate review table (with mandatory unchecked confirmation checkbox). 4-column sidebar displays `Study Evaluation Snapshot` (`ROC-AUC`, `Recall`, `Specificity`, `Accuracy` metrics, algorithm & calibration summary, `Read full model card`) and `Temporary Session Privacy`.
- **Step 2 (`Review before estimating`):** Complete read-only table of every confirmed feature, value, and unit; `Edit information` and `View model estimate` actions.
- **Step 3 (`Results & Explanations`):**
  - Persistent `Warning` notice emphasizing non-diagnostic educational use.
  - 5-column **Primary Estimate Card**: calibrated probability or uncalibrated score in large `tabular-nums`, target name, threshold gauge bar (`0%` to `100%` with operating cutoff marker), and expandable `Review values used` table.
  - 7-column **SHAP Contributions Card**: signed diverging horizontal bar chart (`Primary` vs `Secondary`) with full feature labels and expandable exact-values table.
  - Full-width expandable **Secondary LIME Surrogate** comparison, **Limitations** list, and `Start New Estimate` / `Read model documentation` actions.

### 5.5 Screen: About This Model / Evaluator Registry

- **Header Card & Interactive 3-Domain Selector (`role="tablist"`):** Displays domain name, cohort sample size, and active status.
- **12-Column Technical Documentation (`8` cols specifications + `4` cols charts & governance):**
  - Left: Target & Intended Use, Dataset Provenance & Cohort Characteristics, Features & Preprocessing Table, Train/Validation/Test Design with proportional split bar, Measured Metrics & Confusion Matrix + Bootstrap 95% CIs, Subgroup Evidence Table (or explicit `"Not evaluated"` notice), and Known Limitations.
  - Right: `Performance Graph`, `Global Feature Importance` chart, `Calibration & Uncertainty`, `Explanation Method`, `Evidence Gate & Release Checklist` (`checklist_completion` %), and `Reproduction Information` (`Model Version`, `Artifact URI`, `SHA-256`, `Schema Version`).

## 6. Accessibility and interaction rules

Target WCAG 2.2 AA across both themes:
- Maintain >= 4.5:1 normal text contrast and >= 3:1 UI boundary/focus contrast.
- Visible 3 px `Primary` focus ring with 2 px offset (`*:focus-visible`).
- Semantic headings, landmarks (`header`, `nav`, `main`, `footer`), native `<select>`/`<button>`/`<table>` semantics, and `aria-current="page"` / `aria-selected` / `aria-expanded` states.
- Respect `prefers-reduced-motion` cleanly across all transitions.

## 7. Content style and prohibited patterns

- Never present uncalibrated scores as personal probabilities or model outputs as diagnoses/treatment advice.
- Never invent datasets, metrics, citations, DOIs, IRB approval numbers, latency telemetry, or fake SSO buttons.
- Distinguish measured Arogya Dristhi results from literature findings. Keep `Lifestyle` and `Diabetes` accurately reflecting their live model contracts.
