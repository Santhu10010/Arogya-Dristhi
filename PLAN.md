# Arogya Dristhi — Implementation Roadmap

**Source of truth:** PRD.md, DESIGN.md, ARCHITECTURE.md, DATABASE.md, and API.md.  
**Plan type:** Dependency-aware implementation tasks. Estimates are focused work units of 30–90 minutes each; data licensing, target definition, and model evidence can require additional follow-up. Do not bypass those gates to meet an estimate.  
**MVP architecture:** Local Streamlit UI with in-process Python services. No database, end-user authentication, or HTTP API is required for MVP.  
**Runnable rule:** At the end of every phase, running streamlit run app.py must still start and render a useful screen. Missing/unapproved models show an unavailable or in-progress state, never a crash or placeholder result.

## 1. Delivery sequence

| Phase | Outcome | Depends on |
|---|---|---|
| 1. Foundation | Runnable shell, theme, shared layout, home screen | None |
| 2. Domain and model information | Three domain routes, gated lifestyle page, evaluator model-information pages | Phase 1 |
| 3. Cardiovascular slice | Cardio input → validation → approved model → explanation → result, or safe unavailable state | Phase 2; cardio evidence gate |
| 4. Diabetes slice | Diabetes input → validation → approved model → explanation → result, or safe unavailable state | Phase 2; diabetes evidence gate |
| 5. Report upload (retired) | Historical phase; current workflow uses manual entry and demo presets | — |
| 6. Lifestyle evidence gate | Honest in-progress page; enable prediction only after evidence passes | Phase 2; lifestyle target/data/evaluation |
| 7. Privacy, accessibility, polish | Consistent keyboard, contrast, error, session-clearing, and local privacy behavior | Phases 1–6 |
| 8. Local release | Reproducible install/run, model cards, release review, demo readiness | Phases 1–7 |

The optional HTTP API/database track is deferred to Section 11 and is not a prerequisite for MVP launch.

## 2. Working conventions

- Task IDs are stable references for dependencies.
- Every task is scoped to under two hours; split it further if implementation uncovers broader work.
- Verification means a focused manual check or a small data/model review; this plan does not require automated tests.
- Keep datasets, reports, user inputs, and generated artifacts out of version control unless license/security review permits inclusion.
- Do not mark a model available until its target, provenance, held-out evaluation, metrics, artifact, and limitations are documented.
- UI tokens come only from DESIGN.md; no extra colors or fonts.

## 3. Phase 1 — Foundation

- [x] **F1 — Establish local project setup (45 min)**  
  **Build:** Minimal Python environment and install/run instructions.  
  **Files:** requirements.txt, README.md, .gitignore.  
  **Verify:** Follow setup from a clean environment and launch a temporary Streamlit page. Confirm data/, artifacts/, logs, and uploads are ignored.  
  **Depends on:** None.

- [x] **F2 — Add safe app configuration (45 min)**  
  **Build:** Read documented HEALTHINTEL_* settings with local defaults; bind to 127.0.0.1; validate settings early.  
  **Files:** config/settings.py, .env.example, app.py.  
  **Verify:** Launch without environment variables; check defaults. Supply an invalid setting and confirm a clear message without exposing secrets.  
  **Depends on:** F1.

- [x] **F3 — Centralize approved UI tokens (60 min)**  
  **Build:** Encode exact light/dark colors, typography, spacing, radii, and breakpoints from DESIGN.md.  
  **Files:** config/ui_tokens.py, src/healthintel/ui/theme.py.  
  **Verify:** Compare each token against DESIGN.md; inspect both themes for extra colors or fonts.  
  **Depends on:** F1.

- [x] **F4 — Create shared shell and navigation (60 min)**  
  **Build:** Header/navigation, current-page indication, responsive menu, footer disclaimer, theme selection.  
  **Files:** app.py, src/healthintel/ui/navigation.py, src/healthintel/ui/theme.py.  
  **Verify:** Run at desktop and narrow widths; navigate keyboard-only and check page indication and disclaimer visibility.  
  **Depends on:** F2, F3.

- [x] **F5 — Build shared cards, alerts, and status components (60 min)**  
  **Build:** Reusable card, status badge, inline alert, and loading/empty/error states per DESIGN.md.  
  **Files:** src/healthintel/ui/components.py.  
  **Verify:** Render component states on a temporary showcase page; inspect focus rings and text labels in both themes.  
  **Depends on:** F3.

- [x] **F6 — Add a useful home screen (60 min)**  
  **Build:** Product intro, non-diagnostic notice, and three domain cards. Mark domains unconfigured; lifestyle is in progress.  
  **Files:** app.py, pages/1_Home.py, src/healthintel/ui/components.py.  
  **Verify:** Launch app; confirm all domains are visible and there is no fabricated score or combined health score.  
  **Depends on:** F4, F5.

### Definition of Done

- App starts locally from a clean environment and renders a useful Home screen.
- Navigation, theme, components, disclaimer, and responsive shell follow DESIGN.md.
- No model, dataset, input, or result is fabricated.
- The app remains usable when no model artifact exists.

## 4. Phase 2 — Domain and model information

- [x] **D1 — Define module manifest shape and initial statuses (60 min)**  
  **Build:** Load cardiovascular, diabetes, and lifestyle manifests; keep models in progress/blocked until evidence exists.  
  **Files:** config/modules/cardiovascular.yaml, config/modules/diabetes.yaml, config/modules/lifestyle.yaml, src/healthintel/services/model_registry.py.  
  **Verify:** Load each manifest; missing/malformed metadata gives a safe unavailable state. Lifestyle cannot become available merely because an artifact exists.  
  **Depends on:** F2.

- [x] **D2 — Add domain overview routes (60 min)**  
  **Build:** Overview pages with documented target, supported population, limitations, model status, and input summary.  
  **Files:** pages/2_Cardiovascular.py, pages/3_Diabetes.py, pages/4_Lifestyle.py, src/healthintel/domain/schemas.py.  
  **Verify:** Open each route; missing target data reads unavailable and lifestyle has no prediction action.  
  **Depends on:** D1, D4, F4, F5.

- [x] **D3 — Create evaluator model-information layout (75 min)**  
  **Build:** “About this model” sections for target, cohort, features, preprocessing, splits, model, metrics, calibration, explanations, global feature importance, limitations, and reproduction details.  
  **Files:** pages/5_About_This_Model.py, src/healthintel/ui/global_importance.py, model_cards/cardiovascular.md, model_cards/diabetes.md, model_cards/lifestyle.md.  
  **Verify:** Render incomplete cards; missing details show “Not evaluated” or “Not available,” never blank placeholders or inferred claims.  
  **Depends on:** D1, F5.

- [x] **D4 — Resolve model availability from manifests/artifacts (60 min)**  
  **Build:** Distinguish in-progress, unavailable, and ready; verify version/schema/hash before enabling inference.  
  **Files:** src/healthintel/services/model_registry.py, src/healthintel/domain/schemas.py.  
  **Verify:** Try absent, corrupt, unpublished, and schema-mismatched artifacts; all remain unavailable.  
  **Depends on:** D1.

### Definition of Done

- All three domain destinations render independently with target/status/limitation information.
- Lifestyle is in progress and cannot render a numeric estimate.
- Evaluators can inspect model evidence fields without seeing fabricated metrics.
- Missing artifacts do not prevent app launch.

## 5. Phase 3 — Cardiovascular vertical slice

### Evidence gate

- [x] **C1 — Confirm target and eligible population (60 min)**  
  **Build:** Record label meaning, prediction task, population, positive class, and exclusions from authorized sources.  
  **Files:** config/modules/cardiovascular.yaml, model_cards/cardiovascular.md.  
  **Verify:** Reviewer can explain the output meaning/population. Otherwise keep the module in progress.  
  **Depends on:** D1.

- [x] **C2 — Record data provenance and permissions (60 min)**  
  **Build:** Source/version/license, cohort, label/feature provenance, missingness, and limitations; keep restricted data out of the repo.  
  **Files:** config/modules/cardiovascular.yaml, model_cards/cardiovascular.md, training/README.md.  
  **Verify:** Check provenance against dataset documentation; unresolved permissions keep the module unavailable.  
  **Depends on:** C1.

- [x] **C3 — Freeze feature schema and leakage review (60 min)**  
  **Build:** Stable feature keys, labels, units, ranges, missing-value policy, and target leakage checks.  
  **Files:** src/healthintel/domain/cardiovascular.py, config/modules/cardiovascular.yaml, model_cards/cardiovascular.md.  
  **Verify:** Compare every input to dataset definitions; exclude features revealing the label or future information.  
  **Depends on:** C2.

### Runnable prediction slice

- [x] **C4 — Build cardiovascular form and review step (75 min)**  
  **Build:** Manual form with units/ranges/required states, validation, and pre-prediction review.  
  **Files:** pages/2_Cardiovascular.py, src/healthintel/ui/forms.py, src/healthintel/domain/cardiovascular.py.  
  **Verify:** Valid values reach review; invalid/missing/out-of-scope values do not reach inference and show recovery guidance.  
  **Depends on:** C3, D2.

- [x] **C5 — Add leakage-safe offline training/evaluation (90 min)**  
  **Build:** Baseline and suitable tabular pipeline; split before fitting transforms; capture seed, split counts, confusion matrix, required metrics, and calibration if needed.  
  **Files:** training/common.py, training/cardiovascular/train.py, training/cardiovascular/evaluate.py, training/README.md.  
  **Verify:** Use authorized data; inspect split/config and confirm preprocessing is fitted only on training folds. Do not choose by test results.  
  **Depends on:** C2, C3.

- [x] **C6 — Register versioned cardiovascular artifact (60 min)**  
  **Build:** Store controlled artifact, checksum, schema/model version, evaluation metadata, and manifest; do not publish if evidence is incomplete.  
  **Files:** config/modules/cardiovascular.yaml, src/healthintel/services/model_registry.py, artifacts/cardiovascular/<version>/, model_cards/cardiovascular.md.  
  **Verify:** Check artifact hash/version/schema; missing or mismatched artifacts fail closed.  
  **Depends on:** C5.

- [x] **C7 — Connect prediction, SHAP, and results (90 min)**  
  **Build:** In-process prediction service; correct output label, explanation, values used, model version, limitations, non-diagnostic notice.  
  **Files:** src/healthintel/services/prediction.py, src/healthintel/services/explanation.py, pages/2_Cardiovascular.py, src/healthintel/domain/cardiovascular.py.  
  **Verify:** Walk through an authorized sample input. Confirm the exact values, score/probability semantics, no cross-domain score, and non-causal explanation wording. Without an approved model, confirm safe unavailable state.  
  **Depends on:** C4, C6.

### Definition of Done

- Cardiovascular page works with or without a model artifact.
- If enabled, target, provenance, preprocessing, split, evaluation, artifact, and limitations are documented.
- Inference uses the registered versioned pipeline and matching schema.
- Results follow PRD and DESIGN.md.

## 6. Phase 4 — Diabetes vertical slice

- [x] **T1 — Confirm diabetes target and population (60 min)**  
  **Build:** Specify recorded status vs supported prospective task, positive class, and population limits.  
  **Files:** config/modules/diabetes.yaml, model_cards/diabetes.md.  
  **Verify:** UI wording does not claim future onset without supporting data; disclose narrow-cohort limits if applicable.  
  **Depends on:** D1.

- [x] **T2 — Record diabetes provenance and permissions (60 min)**  
  **Build:** Dataset source/version/license, cohort, label/feature provenance, missingness, and bias notes.  
  **Files:** config/modules/diabetes.yaml, model_cards/diabetes.md, training/README.md.  
  **Verify:** Confirm against source documentation; keep module unavailable if target/license is uncertain.  
  **Depends on:** T1.

- [x] **T3 — Freeze independent diabetes schema and leakage checks (60 min)**  
  **Build:** Domain-specific field keys, units, ranges, missing policy, and exclusion rationale.  
  **Files:** src/healthintel/domain/diabetes.py, config/modules/diabetes.yaml, model_cards/diabetes.md.  
  **Verify:** Confirm schema matches authorized dataset and does not implicitly reuse other domain features.  
  **Depends on:** T2.

- [x] **T4 — Build diabetes form and review step (75 min)**  
  **Build:** Diabetes form, validation, edit/review states, and field-level errors.  
  **Files:** pages/3_Diabetes.py, src/healthintel/ui/forms.py, src/healthintel/domain/diabetes.py.  
  **Verify:** Valid inputs reach review; invalid inputs cannot reach inference.  
  **Depends on:** T3, D2.

- [x] **T5 — Train, evaluate, and register diabetes pipeline (90 min)**  
  **Build:** Leakage-safe training, held-out metrics, optional calibration evidence, checksum, version, and model card.  
  **Files:** training/diabetes/train.py, training/diabetes/evaluate.py, training/common.py, config/modules/diabetes.yaml, artifacts/diabetes/<version>/, model_cards/diabetes.md.  
  **Verify:** Inspect split, metric definitions, class counts, and artifact/schema match; leave unavailable if evidence fails.  
  **Depends on:** T2, T3, C5.

- [x] **T6 — Connect diabetes prediction and results (90 min)**  
  **Build:** Use shared services with diabetes-specific model/schema and explanation.  
  **Files:** src/healthintel/services/prediction.py, src/healthintel/services/explanation.py, pages/3_Diabetes.py, src/healthintel/domain/diabetes.py.  
  **Verify:** Walk through authorized sample input; ensure no cardiovascular artifact is used and probability wording is justified by calibration.  
  **Depends on:** T4, T5.

### Definition of Done

- Diabetes has its own documented target, schema, preprocessing, model, and evaluation.
- Population limitations are visible.
- The app remains runnable when data/model evidence is unavailable.

## 7. Phase 5 — Report upload (retired)

Historical implementation notes below. The current app accepts no report uploads.

- [x] **R1 — Select a supported structured report format (60 min)**  
  **Build:** Choose one bounded format and fields unambiguously mapped to an active module; define allowed file type and size.  
  **Files:** config/modules/cardiovascular.yaml, config/modules/diabetes.yaml, README.md, .env.example.  
  **Verify:** Compare template field names/units with model schemas. If no format qualifies, leave upload disabled and keep manual input.  
  **Depends on:** C3, T3.

- [x] **R2 — Implement local parser boundary (90 min)**  
  **Build:** Parse only documented structured reports; reject unsupported format/size/units/ambiguous fields; clean temporary files. No arbitrary OCR.  
  **Files:** src/healthintel/services/report_parser.py, src/healthintel/utilities/errors.py, config/settings.py.  
  **Verify:** Use a permitted template file; expected fields become candidates; uncertain fields stay blank; report text is absent from logs.  
  **Depends on:** R1.

- [x] **R3 — Add upload, progress, and recovery UI (60 min)**  
  **Build:** Accessible file picker/drop zone, progress text, unsupported-file recovery, and cancel action where supported.  
  **Files:** pages/2_Cardiovascular.py, pages/3_Diabetes.py, src/healthintel/ui/components.py, src/healthintel/services/report_parser.py.  
  **Verify:** Try supported, unsupported, unreadable, oversized, and cancelled uploads; manual entry remains available.  
  **Depends on:** R2.

- [x] **R4 — Add candidate review and explicit confirmation (75 min)**  
  **Build:** Editable field/value/unit/status list; require unchecked confirmation before report values can enter the prediction flow.  
  **Files:** src/healthintel/ui/forms.py, pages/2_Cardiovascular.py, pages/3_Diabetes.py.  
  **Verify:** No prediction before confirmation; uncertain values remain blank; edits appear in pre-prediction review.  
  **Depends on:** R3.

- [x] **R5 — Clear report/session data (45 min)**  
  **Build:** Remove-report and clear-form actions; clear temporary bytes/candidates on removal and session end where practical.  
  **Files:** app.py, src/healthintel/services/report_parser.py, src/healthintel/ui/forms.py.  
  **Verify:** Remove report and confirm candidates clear; session reset gives a clear restart message.  
  **Depends on:** R4.

### Definition of Done

- Only documented formats are accepted.
- Every extracted candidate is editable and explicitly confirmed before prediction.
- Uncertain/unsupported values never enter the model automatically.
- No report or parsed content is stored in database, persistent files, or logs.

## 8. Phase 6 — Lifestyle evidence gate

- [x] **L1 — Implement in-progress lifestyle page (45 min)**  
  **Build:** When the evidence gate is active, explain the blocker and show no score, gauge, prediction form, or rule-based substitute.  
  **Files:** pages/4_Lifestyle.py, config/modules/lifestyle.yaml, model_cards/lifestyle.md.  
  **Verify:** Navigate normally and directly; neither route shows numeric output or prediction action.  
  **Depends on:** D1, D2.

- [x] **L2 — Record lifestyle release checklist (60 min)**  
  **Build:** Target meaning/provenance, population, period, leakage review, license, split, metrics, and limitations required for approval.  
  **Files:** model_cards/lifestyle.md, config/modules/lifestyle.yaml, training/README.md.  
  **Verify:** Evaluator checks every item against source documentation; unanswered items keep module blocked/in progress.  
  **Depends on:** L1.

- [x] **L3 — Add standalone lifestyle training/evaluation only when inputs exist (90 min)**  
  **Build:** Reuse shared safe pipeline only after target and suitable dataset are approved.  
  **Files:** src/healthintel/domain/lifestyle.py, training/lifestyle/train.py, training/lifestyle/evaluate.py, config/modules/lifestyle.yaml, model_cards/lifestyle.md.  
  **Verify:** Target is not present in inputs; v1.1.0 used the original NHANES 2021-2023 training and validation partitions and a separate NHANES 2013-2014 external cohort. External performance was weak (ROC-AUC 0.5347; recall 0.1181), so the model is available only for local academic behavior demonstration, not as an individual estimate.  
  **Depends on:** L2, C5; requires approved target/data.

- [x] **L4 — Enable lifestyle inference only after review (90 min)**  
  **Build:** Add its own form and inference contract only if evidence review passes.  
  **Files:** pages/4_Lifestyle.py, src/healthintel/domain/lifestyle.py, src/healthintel/services/model_registry.py, src/healthintel/services/prediction.py, config/modules/lifestyle.yaml.  
  **Verify:** Enabled only as a local academic model-behavior demonstration after review. The page prominently discloses weak external performance, uncalibrated score semantics, and the lack of a reliable individual estimate; it uses the independent lifestyle schema and model and does not combine domain scores.  
  **Depends on:** L3 and documented approval; otherwise deferred.

### Definition of Done

- The evidence-gated state offers no lifestyle prediction. A demo-only release requires target/data/leakage review and an independent evaluation; weak performance must be disclosed before input and beside each result.
- The gate cannot be bypassed by a direct URL or stale session.
- Lifestyle is never described as a health-risk estimate; any approved output remains its documented recorded-status model score.

## 9. Phase 7 — Privacy, accessibility, and polish

- [x] **P1 — Review keyboard flow and focus behavior (60 min)**  
  **Build:** Logical tab order, visible focus, labels, error-summary focus, dialog focus handling, keyboard menus.  
  **Files:** src/healthintel/ui/navigation.py, src/healthintel/ui/forms.py, src/healthintel/ui/components.py, pages/*.py.  
  **Verify:** Complete active flows keyboard-only; check focus visibility and return after dialogs.  
  **Depends on:** F4 and phases 2–6.

- [x] **P2 — Check contrast and responsive layouts (60 min)**  
  **Build:** Approved token pairings, non-color status markers, narrow-screen layout, accessible tables.  
  **Files:** config/ui_tokens.py, src/healthintel/ui/theme.py, src/healthintel/ui/components.py, pages/*.py.  
  **Verify:** Inspect both themes and DESIGN.md breakpoints; warnings/limitations remain visible.  
  **Depends on:** F3 and phases 2–6.

- [x] **P3 — Remove sensitive values from logs/temp files (45 min)**  
  **Build:** Safe log fields, temporary-file cleanup, sanitized UI errors, no report/value logging.  
  **Files:** src/healthintel/utilities/logging_config.py, src/healthintel/utilities/errors.py, src/healthintel/services/report_parser.py, src/healthintel/services/prediction.py.  
  **Verify:** Trigger representative errors and inspect logs/UI for names, raw values, report text, stack traces, or filesystem paths.  
  **Depends on:** R2, C7, T6.

- [x] **P4 — Review result language and evidence labels (45 min)**  
  **Build:** Verify target, score/probability distinction, threshold, explanation scope, non-diagnostic notice.  
  **Files:** pages/*.py, model_cards/*.md, config/modules/*.yaml.  
  **Verify:** Ensure no diagnosis, causal statement, treatment advice, uncalibrated probability, or paper result presented as project performance.  
  **Depends on:** C7, T6; L4 if enabled.

### Definition of Done

- Active flows meet DESIGN.md accessibility and responsive behavior.
- No user values or report text are persisted/logged.
- Errors are recoverable and never produce fabricated outputs.
- Result language describes research estimates and model behavior.

## 10. Phase 8 — Local release

- [x] **S1 — Prepare clean-install runbook (60 min)**  
  **Build:** Document environment, dependencies, optional artifact placement, launch, troubleshooting.  
  **Files:** README.md, requirements.txt, .env.example.  
  **Verify:** Follow instructions from a clean local environment.  
  **Depends on:** F1 and phases 2–7.

- [x] **S2 — Complete model cards and release checklist (60 min)**  
  **Build:** Fill results/provenance only from completed evaluations; state missing external/subgroup evidence; confirm lifestyle status.  
  **Files:** model_cards/*.md, config/modules/*.yaml, README.md.  
  **Verify:** Compare model cards, manifests, and evaluation reports; no unsupported or inconsistent claim remains.  
  **Depends on:** C6, T5; L3/L4 only if lifestyle is approved.

- [x] **S3 — Confirm local-only launch and privacy behavior (45 min)**  
  **Build:** Confirm loopback bind, no DB/API dependency, temporary uploads, and no external runtime calls.  
  **Files:** config/settings.py, README.md, .env.example, .gitignore.  
  **Verify:** Start with defaults and no database/network credentials; confirm app works.  
  **Depends on:** F2, R5, P3.

- [x] **S4 — Run academic demo walkthrough (60 min)**  
  **Build:** Document home, domain statuses, manual input, fictional demo presets, results, model information, limitations.
  **Files:** README.md, model_cards/*.md.  
  **Verify:** A second person can follow it and distinguish model results from literature findings and gated modules.  
  **Depends on:** S1–S3.

### Definition of Done

- Clean install and local launch work from documented steps.
- App remains useful with approved model artifacts; missing modules are clearly unavailable.
- Model cards, manifests, and outputs agree.
- No remote deployment, accounts, database writes, report retention, HTTP API, or external runtime service is implied in MVP.

## 11. Deferred optional track — database, HTTP API, hosted authentication

Not part of MVP under ARCHITECTURE.md and API.md. Start only after a deployment/persistence requirement is approved and source documents are updated consistently.

- [ ] **O1 — Approve a concrete persistence need and retention policy (60 min)**  
  **Build:** Specify which catalog/evaluation metadata requires persistence, ownership, retention, backup, and deletion. Do not include user assessments by assumption.  
  **Files:** PRD.md, ARCHITECTURE.md, DATABASE.md.  
  **Verify:** Source requirements state stored data and explicitly exclude unapproved data.  
  **Depends on:** Phase 8.

- [ ] **O2 — Implement catalog migrations and RLS (90 min)**  
  **Build:** PostgreSQL schema, roles, migrations, release validation, read-only runtime role as in DATABASE.md.  
  **Files:** migrations/, src/healthintel/services/model_registry.py, README.md.  
  **Verify:** Apply to clean database; runtime role cannot write or see unpublished/soft-deleted rows.  
  **Depends on:** O1.

- [ ] **O3 — Define remote authentication and authorization (90 min)**  
  **Build:** Choose identity provider, HTTP roles, session/token lifetime, access checks, and abuse controls.  
  **Files:** PRD.md, ARCHITECTURE.md, API.md, README.md.  
  **Verify:** Review confirms remote unauthenticated access is blocked and admin/migration credentials never enter request process.  
  **Depends on:** O1; before network exposure.

- [ ] **O4 — Add only approved mapped API routes (90 min per resource group)**  
  **Build:** Implement versioned routes from API.md; prediction stays transient unless persistence/privacy are separately approved.
  **Files:** src/healthintel/api/, API.md, src/healthintel/services/.  
  **Verify:** Every route maps to a PRD feature and DATABASE.md table; routes without both remain excluded.  
  **Depends on:** O2, O3.

- [ ] **O5 — Deploy hosted demo after privacy review (90 min)**  
  **Build:** TLS, access controls, secrets, monitoring, metadata backups, retention behavior.  
  **Files:** deployment/, .env.example, README.md, ARCHITECTURE.md.  
  **Verify:** Confirm no health report/input leaves the app unexpectedly and remote access is limited to approved users.  
  **Depends on:** O3, O4, deployment/privacy approval.

### Definition of Done

- New routes map to both PRD features and database tables, or are explicitly transient with the no-table gap approved.
- RLS, database roles, and remote authentication are enforced and reviewed.
- Persistence and hosting behavior are documented before health data could be stored/transmitted.

## 12. Critical gates and blockers

- **Target/data not ready:** Keep the module runnable in an in-progress state; do not substitute an unsupported target/dataset.
- **Lifestyle release:** L3 training and external evaluation are complete. L4 is enabled only for a local academic behavior demonstration with prominent performance warnings; individual-facing health estimates remain unsupported.
- **Report template absent:** Keep manual input available; do not claim arbitrary PDF/OCR support.
- **No approved model artifact:** Show model unavailable; never use another domain's model or a mock score.
- **Remote/API/database need appears:** Update source documents and resolve auth/privacy/persistence gaps before implementation.

## 13. MVP exit checklist

- [x] App launches locally and remains usable when optional modules/artifacts are unavailable.
- [x] Cardiovascular and diabetes have independent target/data/schema/model/evaluation evidence before predictions are enabled.
- [x] Lifestyle shows no prediction until its distinct evidence gate passes.
- [x] Manual inputs are checked against each versioned feature contract.
- [x] Inputs are reviewed before prediction. Report upload has been retired.
- [x] Results show values used, correct score/probability terminology, explanation scope, model version, limitations, and non-diagnostic notice.
- [x] No combined score, persistent assessment/report storage, HTTP API, or external runtime service is introduced in MVP.
- [x] UI follows DESIGN.md and evaluator information follows PRD.md.
