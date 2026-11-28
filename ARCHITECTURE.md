# Arogya Dristhi — Architecture

**Status:** Proposed MVP architecture, derived from [PRD.md](PRD.md) and [DESIGN.md](DESIGN.md).  
**Scope:** Architecture only; this document does not add application code.  
**Deployment assumption:** Local React + FastAPI prototype. No hosted service or persistent user database is required for the MVP.

> **Implemented demonstration boundary (2026-11-22):** The Vite/React client calls a local FastAPI application. FastAPI is the sole request-serving backend and delegates prediction, artifact validation, SHAP/LIME generation, and report parsing to the Python `healthintel` modules. The retired TypeScript server must not be restored. All three modules are exposed only as independent, uncalibrated experimental academic-demo scores; no combined score is permitted.

## 1. Architecture goals and constraints

- Keep the prototype easy to run, inspect, and reproduce with common Python tools.
- Keep each prediction domain's target, schema, preprocessing, model, threshold, explanation, and model card independent.
- Keep user inputs and uploaded reports in the active local session by default; do not persist them or send them to third parties.
- Make the lifestyle model unavailable until its target, labeled data, and evaluation pass the PRD evidence gate.
- Make the interface follow DESIGN.md tokens and states. Centralize UI token values; do not add colors or fonts in feature code.
- Avoid accounts, distributed services, a database, microservices, cloud infrastructure, and runtime external APIs in the MVP.

## 2. Recommended stack

| Layer | Recommendation | Reason |
|---|---|---|
| Frontend | React + TypeScript with Vite, using the approved design tokens and reusable components | Keeps the supplied interface while ensuring browser code never implements model logic. |
| Backend / application layer | Python FastAPI plus `healthintel` Python modules; scikit-learn Pipelines for preprocessing and prediction | Keeps preprocessing and prediction in trusted Python artifacts and provides a small local HTTP boundary. |
| Model and explanations | scikit-learn; SHAP where compatible with the selected tabular model | These are established Python tools that support reproducible tabular workflows and the PRD's primary explanation method. |
| Report parsing | Local Python parser for explicitly supported, structured report formats; choose a parser only after the supported template is defined | The PRD excludes arbitrary report OCR and requires user review/confirmation before use. |
| Database | None in MVP; use versioned JSON/YAML model manifests and model-card Markdown, plus versioned model artifacts | No user account, history, or persistent input feature is required; avoiding a database reduces retention and privacy risk. |
| Training data | Local, access-controlled files outside version control; dataset source/version/license recorded in manifests | Prevents accidental publication of restricted or sensitive data and supports provenance tracking. |
| Hosting | Run locally with Vite and FastAPI using a documented Python/Node environment | Keeps health inputs local and is the simplest repeatable academic demonstration path. |
| Optional packaging | A pinned requirements file; add a small Docker image only if a repeatable deployment environment is later needed | Keeps local setup reproducible without requiring containers for the first release. |
| Third-party services | None at runtime | Prediction, explanation, and supported file parsing can run locally; health inputs should not be sent to outside services in the MVP. |

### Architectural boundary

The MVP is a single-process application with a clear internal service boundary:

**Streamlit pages → input validation and workflow services → domain model service → local model artifact.**

The UI does not implement model preprocessing or prediction logic itself. Training and evaluation are offline workflows separate from the interactive prediction path.

## 3. System context and data flow

### Runtime flow

1. The user selects a domain and enters values manually or uploads a supported report.
2. If a report is used, local parsing returns candidate field/value/unit records only. It does not submit a prediction.
3. The UI displays candidates for editing and explicit confirmation. Uncertain or unsupported fields stay blank.
4. The workflow service validates required fields, types, units, ranges, and module eligibility against that domain's schema.
5. The prediction service loads the selected domain's approved manifest and versioned pipeline. It rejects disabled, missing, or incompatible model artifacts.
6. The pipeline applies the exact fitted preprocessing and model. The explanation service produces the local explanation when the method is supported.
7. The UI renders the output using the model's declared output type, values used, model version, limitations, and non-diagnostic wording.
8. Inputs, reports, and outputs remain in process/session memory only for the active workflow by default. No database write or external network call occurs.

### Data-flow map

    User → Streamlit UI → input validation and domain schema → prediction service
    User → supported report upload → local report parser → candidate values → user review/confirmation → validation
    Prediction service → versioned preprocessing/model pipeline → prediction and explanation → Streamlit UI → user
    Approved dataset files → offline training/evaluation → model artifact + manifest + model card → local model registry
    Runtime third-party services: none; health inputs and reports do not leave the local app. Supabase Authentication is integrated exclusively for researcher identity and session gating (email/password over HTTPS with server-side token verification via get_user(jwt)); no health inputs, reports, predictions, or model explanations are ever sent to Supabase or remote storage.

### Training and release flow

1. Obtain each dataset under its license/access conditions and keep source files outside public version control.
2. Validate target and feature provenance; detect leakage and duplicates where possible.
3. Split before fitting transformations. Fit preprocessing only inside training data/folds; reserve a final test set.
4. Save model artifact, feature schema, split/configuration identifiers, measured metrics, calibration details where applicable, explanation configuration, and limitations.
5. Create/update the model manifest and model card. A reviewer enables a module only after its PRD evidence and acceptance criteria pass.
6. The lifestyle manifest remains disabled until the standalone target/data/evaluation gate is documented.

## 4. State management

### User-interface state

- Use Streamlit's session state for the current page/step, selected domain, validated form values, temporary parsed candidates, confirmation status, and current result.
- Keep state minimal and keyed by domain. Do not put raw report contents or unnecessary personal details into logs, URLs, query parameters, or persistent files.
- Store only normalized values needed for the active prediction; clear temporary upload bytes and derived values on explicit removal, workflow completion where practical, and session end.
- Do not treat session state as a durable record or as a source of truth for model configuration.
- Model manifests, schemas, and artifacts on disk are the source of truth for model availability/version. The UI must not infer that a model is ready simply because a page exists.
- Keep cardiovascular, diabetes, and lifestyle state separate. Switching domains must not reuse fields or outputs across modules.

### Prediction state

Use a small explicit workflow state sequence:

    domain_selected → entering_values → report_review (optional) → input_review → predicting → result

Recoverable states include validation_error, upload_error, and model_unavailable. A state transition occurs only after the relevant validation succeeds. A lifestyle request in a gated state transitions to its explanation page, never to predicting.

## 5. Error-handling strategy

### User-facing errors

- Validate inputs at the UI boundary for immediate field-level feedback, then validate again in the service/schema layer before prediction.
- Use field-level messages for correctable values and a concise error summary after a failed submission.
- For unsupported files, uncertain units, extraction failures, missing required fields, out-of-range values, disabled models, or corrupt artifacts, state what happened and the next safe action.
- Preserve valid form values after recoverable errors. Never silently coerce a value, infer a missing field, substitute a model, or show a fabricated result.
- Distinguish expected limitations/in-progress states (Warning or neutral informational treatment) from failures (Error), following DESIGN.md.
- Keep model limitations and non-diagnostic notices visible independently of transient notifications.

### Logging and operational errors

- Log technical exception type, operation, domain, and a correlation/request identifier where useful; do not log names, raw health values, report contents, or extracted text.
- Show a plain-language message to the user; retain technical detail in local logs for debugging without sensitive payloads.
- Catch errors at boundaries: upload parsing, schema validation, model artifact loading, inference, and explanation generation.
- If explanation generation fails but prediction succeeded, do not silently omit the explanation: show the model result only if the PRD's result requirements can still be met; otherwise fail closed with a clear unavailable message. Record this policy in the module contract.
- Treat missing/corrupt/incompatible model artifacts as module unavailable. Do not fall back to another domain's model or an unversioned artifact.
- Keep third-party service failures out of the normal request path because no runtime external service is planned.

## 6. Folder and file structure

Proposed repository layout. data/ and generated model artifacts are local/private by default; only safe manifests and documentation belong in version control. These are planned locations, not claims that files already exist.

    healthintel-ai/
    ├── README.md
    ├── PRD.md
    ├── DESIGN.md
    ├── ARCHITECTURE.md
    ├── requirements.txt
    ├── .env.example
    ├── .gitignore
    ├── app.py                         # Streamlit entry point
    ├── config/
    │   ├── settings.py                # Environment and path settings
    │   ├── ui_tokens.py               # Exact DESIGN.md tokens; no feature-specific colors
    │   └── modules/
    │       ├── cardiovascular.yaml    # Target, schema, model version, status, limitations
    │       ├── diabetes.yaml
    │       └── lifestyle.yaml         # Disabled until evidence gate passes
    ├── pages/
    │   ├── 1_Home.py
    │   ├── 2_Cardiovascular.py
    │   ├── 3_Diabetes.py
    │   ├── 4_Lifestyle.py
    │   └── 5_About_This_Model.py
    ├── src/
    │   └── healthintel/
    │       ├── __init__.py
    │       ├── domain/
    │       │   ├── schemas.py         # Shared schema interfaces and validation
    │       │   ├── cardiovascular.py  # Domain-specific schema/service adapter
    │       │   ├── diabetes.py
    │       │   └── lifestyle.py
    │       ├── services/
    │       │   ├── prediction.py      # Loads approved module pipeline and predicts
    │       │   ├── explanation.py     # SHAP adapter and explanation formatting
    │       │   ├── report_parser.py   # Only explicitly supported structured formats
    │       │   └── model_registry.py  # Reads manifests and resolves local artifacts
    │       ├── ui/
    │       │   ├── components.py      # Shared cards, alerts, buttons, status views
    │       │   ├── forms.py
    │       │   ├── navigation.py
    │       │   └── theme.py           # Applies DESIGN.md tokens and light/dark mode
    │       └── utilities/
    │           ├── errors.py
    │           ├── logging_config.py
    │           └── units.py
    ├── training/
    │   ├── README.md                  # Reproduction and data access instructions
    │   ├── common.py                  # Shared leakage-safe training helpers
    │   ├── cardiovascular/
    │   │   ├── train.py
    │   │   └── evaluate.py
    │   ├── diabetes/
    │   │   ├── train.py
    │   │   └── evaluate.py
    │   └── lifestyle/
    │       ├── train.py               # Not run until target/data gate passes
    │       └── evaluate.py
    ├── model_cards/
    │   ├── cardiovascular.md
    │   ├── diabetes.md
    │   └── lifestyle.md
    ├── artifacts/                     # Local model binaries; usually ignored by Git
    │   ├── cardiovascular/
    │   │   └── <version>/
    │   ├── diabetes/
    │   │   └── <version>/
    │   └── lifestyle/
    │       └── <version>/
    ├── data/                          # Local only; do not commit restricted/raw data
    │   ├── raw/
    │   ├── interim/
    │   └── processed/
    └── reports/                       # Generated evaluation outputs; review before sharing
        ├── cardiovascular/
        ├── diabetes/
        └── lifestyle/

### Structure notes

- The pages/ files compose screens; shared presentation primitives belong in src/healthintel/ui/.
- Domain adapters define separate schemas and call the shared prediction service with the correct module manifest.
- Training code is offline and never imported by the Streamlit request path.
- artifacts/, data/, local logs, uploaded reports, and generated files should be excluded from Git unless a specific safe artifact is approved for publication.
- Model cards and manifests must not contain patient-level data.
- Add package/build complexity only if the project outgrows this simple layout.

## 7. Naming conventions and code style

### Names

- Python modules/files: snake_case.py.
- Python functions and variables: snake_case; classes: PascalCase; constants: UPPER_SNAKE_CASE.
- Domain keys and artifact folders: cardiovascular, diabetes, lifestyle in lowercase.
- Model artifacts: <domain>_<target-slug>_v<major>_<minor>_<patch>.<format>; include a manifest that binds artifact to schema and evaluation report.
- Feature keys: stable snake_case identifiers; keep display label, unit, type, allowed range, and required status in the module schema rather than duplicating them in page code.
- Environment variables: uppercase HEALTHINTEL_ prefix.
- UI labels use sentence case and plain-language wording per DESIGN.md.

### Style

- Target Python 3.11 or newer, pinned to a compatible minor version in the environment documentation.
- Follow PEP 8; use type hints on service, schema, and model-loading boundaries.
- Keep UI page modules thin. Put validation, parsing, prediction, and explanation behavior in named functions in the service/domain layers.
- Prefer small functions with explicit inputs/outputs; avoid hidden global state beyond app configuration and Streamlit session state.
- Use scikit-learn Pipeline/ColumnTransformer (where appropriate) so training and inference use the same fitted transforms.
- Do not use pickle/joblib artifacts from untrusted sources. Load only project-controlled, versioned artifacts.
- Add docstrings to public functions and comments for non-obvious safety, data leakage, or model-contract decisions.
- Use structured error types for expected boundary failures; do not expose stack traces or sensitive values in the UI.
- Centralize all UI colors, fonts, spacing, and radii in the UI token/theme layer and keep them exactly aligned to DESIGN.md.

## 8. Environment variables

The MVP should run without secrets and with safe local defaults. Do not put health data or credentials in environment variables.

| Variable | Required | Default / purpose |
|---|---|---|
| HEALTHINTEL_ENV | No | local; environment label such as local or demo |
| HEALTHINTEL_LOG_LEVEL | No | INFO; local application logging level |
| HEALTHINTEL_HOST | No | 127.0.0.1; local-only bind by default |
| HEALTHINTEL_PORT | No | 8501; Streamlit port |
| HEALTHINTEL_MODEL_DIR | No | artifacts/; root path for versioned model artifacts |
| HEALTHINTEL_MODULE_CONFIG_DIR | No | config/modules/; module manifests |
| HEALTHINTEL_DATA_DIR | No | data/; local training data root, never a runtime upload destination |
| HEALTHINTEL_MAX_UPLOAD_MB | No | Conservative configured limit; set explicitly before enabling report upload |
| HEALTHINTEL_TEMP_DIR | No | OS temporary directory; temporary report handling only |
| HEALTHINTEL_THEME | No | system; light, dark, or system, using DESIGN.md only |

No database URL, cloud credential, analytics key, or third-party API key is needed for MVP. If a later deployment adds one, document its purpose, data flow, access controls, and privacy impact before configuration.

## 9. Scalability and performance

### MVP expectations

- A single local process is sufficient for a small academic demonstration with tabular models and modest datasets.
- Load each model once per process using Streamlit resource caching; cache only trusted, versioned artifacts. Keep user inputs and results in session state, not shared resource cache.
- Use bounded upload sizes and parse locally. Process only declared supported report formats; avoid OCR or expensive whole-document interpretation.
- Keep inference synchronous for the MVP. If a model call becomes slow, show accessible progress feedback and prevent duplicate submissions.
- Compute explanation output only for the selected prediction and compatible model. Cache static global model information separately from user-specific explanation values.
- Keep training, cross-validation, calibration, and evaluation offline; never retrain from the UI.
- Do not load raw datasets into the interactive application.

### Growth path (only when justified)

- For multiple concurrent users or hosted access, first measure bottlenecks and decide whether a separate API is needed. A small FastAPI service is a later option, not an MVP requirement.
- If durable audit/model metadata is required, introduce a database only after defining retention, access, deletion, and privacy needs. Do not persist raw user reports by default.
- For hosted deployment, use a managed Python/Streamlit-capable host with TLS and access controls, and perform a privacy/security review before processing health data. Keep local-only as the default until that review.
- Larger artifacts can move to controlled object storage only when needed, with artifact checksums, version metadata, access controls, and a documented rollback.
- Add job queues, distributed caches, containers, orchestration, or autoscaling only after measured performance or availability requirements justify them.

## 10. Security, privacy, and model safety boundaries

- Bind to localhost by default. Any network-accessible deployment is a deliberate configuration change with authentication/access and privacy review.
- No third-party request receives report content, health input, prediction, or explanation in the MVP.
- Do not persist identifiable user inputs or report files. Avoid request/session logging of clinical values.
- Validate file type, size, and parser support before parsing; treat uploaded files as untrusted input; clean temporary files after use.
- Keep training datasets, restricted files, and model binaries out of public version control unless explicitly licensed and approved.
- Validate manifest schema and expected artifact path/version before loading; fail closed for absent or mismatched artifacts.
- Model output and explanations are descriptive outputs of a research model. They do not establish diagnosis, causality, clinical validity, or a unified health assessment.

## 11. Decisions still open

- Dataset, target, feature schema, model algorithm, operating threshold, and model version for each domain.
- Suitable standalone lifestyle target and labeled dataset; lifestyle remains disabled until resolved.
- Supported report template, file types, parser, upload-size limit, and extraction coverage.
- Whether local model artifacts are supplied with the project or built by the evaluator from authorized data.
- Any future hosting, authentication, persistence, or external service requirement.

No architecture decision here resolves these evidence and data-provenance questions. They must be recorded in each module's contract and model card before that module is presented as available.
