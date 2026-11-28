# Arogya Dristhi — API Contract

**Status:** Implemented local FastAPI contract for the experimental academic demonstration.
**Sources of truth:** PRD.md, ARCHITECTURE.md, and DATABASE.md.  
**MVP boundary:** The local React client calls the FastAPI application at `/api`. The API uses only Python artifact-backed services; it does not delegate prediction logic to the browser.

## 1. Source-of-truth alignment and flagged gaps

Every route below maps to a PRD feature and to one or more DATABASE.md metadata tables, or is explicitly flagged as transient with no persistence table.

| Route group | PRD mapping | Database mapping | Status / note |
|---|---|---|---|
| Intro presentation | FR-1 domain entry point (one-time branded intro) | **None by design** | Transient presentation route; no persistence, no API endpoint in MVP. The Intro page is a Streamlit page shown once per session before Home. |
| Domain catalog | FR-1 domain selection and information | health_domains, model_versions | Mapped |
| Model catalog/features | FR-1, FR-6 evaluator-facing model information | model_versions, model_features | Mapped |
| Dataset provenance | FR-6 evaluator information; dataset provenance requirements | datasets, model_dataset_usage | Mapped |
| Evaluation/release status | FR-4 output metadata, FR-6 evaluator information, release acceptance criteria | model_evaluations, evaluation_metrics, evaluation_class_counts, model_release_reviews | Mapped |
| Report extraction | FR-3 constrained report upload and user confirmation | model_features (to resolve the allowed fields); **no reports/extractions table by design** | Transient response only; uploaded report/candidates are not persisted. A persistent report resource would be an unapproved feature/schema gap. |
| Prediction | FR-2, FR-4, FR-5 | model_versions, model_features (read for inference); **no predictions/assessments table by design** | Transient response only; input, output, and explanation are not saved. A prediction-history API would be an unapproved feature/schema gap. |

No endpoint is provided for accounts, saved assessments, report storage, prediction history, model training, changing model status, or editing catalog records: those features are absent from the PRD or prohibited by its MVP/privacy boundary. Database writes for catalog/release work remain controlled migration or maintainer workflows, not public REST endpoints.

## 2. API-wide conventions

### Base URL and media types

- Base path: /api/v1
- Local development base URL: http://127.0.0.1:8000/api/v1 when running Vite (`npm run dev`), or http://127.0.0.1:3000/api/v1 when serving the built SPA with FastAPI (`npm start`).
- Request/response encoding: UTF-8 JSON.
- JSON endpoints send Accept: application/json and Content-Type: application/json when a body exists.
- Report upload uses multipart/form-data; the client must set the multipart boundary.
- Error responses use Content-Type: application/problem+json.
- Timestamps are ISO 8601/RFC 3339 UTC strings ending in Z.

### Authentication and roles

Supabase Authentication is integrated exclusively for researcher identity and session gating (email/password over HTTPS with server-side token verification via get_user(jwt)). No health inputs, reports, predictions, or model explanations are ever sent to Supabase or remote storage.

If a future deployment is reachable off-machine, authentication and authorization are a release prerequisite. The PRD/DATABASE.md do not define an HTTP identity provider or end-user role, so this document does not invent one. The HTTP app must then authenticate users through an approved mechanism, continue using healthintel_app for reads, and keep catalog-admin and migrator privileges outside the request-serving process. No admin HTTP role or write endpoint is defined.

### Request headers

| Header | Required | Meaning |
|---|---|---|
| Accept | Yes | application/json, or application/problem+json for errors |
| Content-Type | For JSON/multipart bodies | application/json or multipart/form-data |
| Authorization | No for loopback-only local API | No account system exists in the PRD; do not accept credentials unless a future auth design is approved |
| X-Request-ID | No | Client correlation ID; server generates one if absent and returns it in response and error body |

Do not send health data in headers, URL query parameters, cookies, or request IDs.

### Pagination, filtering, and sorting

Collection endpoints use offset pagination:

- limit: optional integer, default 25, maximum 100.
- offset: optional integer >= 0, default 0.
- Response contains items, limit, offset, and total.
- Sort fields are allow-listed per endpoint. Unknown fields or directions return 400.
- Filters are exact-match unless noted. Unsupported filters return 400 rather than being ignored.
- No pagination is used for a single resource, its features, or the usually small evaluation list; those responses remain bounded by the model's catalog size.

### Rate limits

The MVP has no HTTP API; these are proposed safeguards if the adapter is added:

- Local loopback: no hard throttle by default; enforce upload size and prevent duplicate in-flight submissions.
- Any future network-accessible deployment: 120 read requests/minute per authenticated principal; 20 prediction requests/minute; 5 report-extraction requests/minute. Maximum upload size is configured by HEALTHINTEL_MAX_UPLOAD_MB and must be disclosed in the UI.
- Return 429 with Retry-After seconds when a limit is exceeded. Do not log request bodies to enforce limits.
- These limits are starting values, not measured capacity guarantees; review them before deployment.

### API versioning

- Major version is part of the path: /api/v1.
- Within a major version, additive response fields and optional query parameters are compatible changes. Clients must ignore unknown response fields.
- Removing/renaming fields, changing requiredness, changing meanings, or changing output semantics requires a new major path, e.g. /api/v2.
- Document deprecation in the API docs and response Deprecation/Sunset headers. For a hosted API, target at least six months' notice where feasible.
- Model version is separate from API version and must be returned in every prediction and model metadata response.
- Never silently change a model target, feature schema, threshold, or probability interpretation under the same model version.

## 3. Standard error format

All errors use RFC 9457-style Problem Details with stable extension fields:

~~~json
{
  "type": "https://arogyadristhi.invalid/problems/validation-error",
  "title": "Input validation failed",
  "status": 422,
  "detail": "One or more supplied fields do not meet this model's input requirements.",
  "instance": "/api/v1/domains/cardiovascular/predictions",
  "code": "INPUT_VALIDATION_FAILED",
  "request_id": "req_01J9EXAMPLE",
  "errors": [
    {
      "field": "age_years",
      "code": "OUT_OF_RANGE",
      "message": "Enter a value within the supported range."
    }
  ]
}
~~~

Rules:

- type is a stable problem URI; title is short; status matches the HTTP status; detail is safe, plain-language guidance.
- code is a stable machine-readable code. errors is optional and used for field-level problems.
- Never include stack traces, health input values, uploaded text, model internals, or secrets in an error.
- A request_id is returned in the X-Request-ID response header for both success and error responses.
- 404 responses do not reveal whether a private artifact exists.

## 4. Endpoints by resource

### 4.1 Domain catalog

#### GET /api/v1/domains

- **Purpose:** List the three domain entry points and their availability state for the home screen.
- **PRD feature:** FR-1.
- **Database tables:** health_domains; published model_versions for active model summary.
- **Authentication:** No for loopback-only local API; HTTP role is not defined by the PRD. Database access uses read-only healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Query:** limit, offset; status=active|in_progress|archived; sort=domain_key|display_name|status; order=asc|desc.
- **Success 200 example:**

~~~json
{
  "items": [
    {
      "domain_key": "cardiovascular",
      "display_name": "Cardiovascular",
      "status": "active",
      "model_version": "1.0.0"
    },
    {
      "domain_key": "diabetes",
      "display_name": "Diabetes",
      "status": "active",
      "model_version": "1.0.0"
    },
    {
      "domain_key": "lifestyle",
      "display_name": "Lifestyle",
      "status": "active",
      "model_version": "1.1.0"
    }
  ],
  "page": {"limit": 25, "offset": 0, "total": 3}
}
~~~

- **Errors:** 400 INVALID_QUERY (invalid filter/sort/pagination); 429 RATE_LIMITED; 500 INTERNAL_ERROR.

#### GET /api/v1/domains/{domain_key}

- **Purpose:** Return a domain overview, target/population information, status, and current model summary before data entry.
- **PRD feature:** FR-1 and domain requirements in PRD section 6.
- **Database tables:** health_domains, model_versions.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Path values:** domain_key is cardiovascular, diabetes, or lifestyle.
- **Success 200 example:**

~~~json
{
  "domain_key": "lifestyle",
  "display_name": "Lifestyle",
  "status": "active",
  "description": "Academic model-behavior demonstration for self-reported weekday sleep status; external performance is weak.",
  "prediction_available": true,
  "current_model": {"version": "1.1.0", "status": "published", "output_kind": "uncalibrated score"},
  "limitations": ["External ROC-AUC 0.5347 and recall 0.1181; not a reliable individual estimate or health-risk score."]
}
~~~

- **Errors:** 400 INVALID_DOMAIN_KEY (malformed key); 404 DOMAIN_NOT_FOUND; 429 RATE_LIMITED; 500 INTERNAL_ERROR.

### 4.2 Model catalog and input schema

#### GET /api/v1/domains/{domain_key}/models

- **Purpose:** List released model versions for a domain; default behavior returns published versions only.
- **PRD feature:** FR-1, FR-4, and FR-6.
- **Database tables:** model_versions, health_domains.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Query:** limit, offset; status=published|retired (draft/blocked are never exposed to the app reader); sort=version|published_at; order=asc|desc.
- **Success 200 example:**

~~~json
{
  "items": [
    {
      "model_version_id": 14,
      "domain_key": "cardiovascular",
      "version": "1.0.0",
      "status": "published",
      "target_name": "Presence of heart disease (angiographic disease status > 0)",
      "output_kind": "score",
      "published_at": "2026-10-15T09:30:00Z"
    }
  ],
  "page": {"limit": 25, "offset": 0, "total": 1}
}
~~~

- **Errors:** 400 INVALID_QUERY; 404 DOMAIN_NOT_FOUND; 429 RATE_LIMITED; 500 INTERNAL_ERROR.

#### GET /api/v1/models/{model_version_id}

- **Purpose:** Return the model card summary and declared target/output semantics.
- **PRD feature:** FR-4 and FR-6.
- **Database tables:** model_versions, health_domains.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Success 200 example:**

~~~json
{
  "model_version_id": 14,
  "domain_key": "cardiovascular",
  "version": "1.0.0",
  "target": {
    "name": "Presence of heart disease (angiographic disease status > 0)",
    "definition": "Dataset-specific target definition from the approved model contract.",
    "positive_class": "positive class as documented"
  },
  "eligible_population": "Population described in the model card.",
  "intended_use": "Educational/research estimate; not a diagnosis.",
  "algorithm_name": "Documented model algorithm",
  "threshold_value": null,
  "output_kind": "score",
  "probability_calibrated": false,
  "artifact_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "schema_version": "1",
  "published_at": "2026-10-15T09:30:00Z",
  "limitations": ["Use only within the evaluated population."]
}
~~~

- **Errors:** 400 INVALID_ID; 404 MODEL_NOT_FOUND; 429 RATE_LIMITED; 500 INTERNAL_ERROR.

#### GET /api/v1/models/{model_version_id}/features

- **Purpose:** Return the exact supported fields, types, units, ranges, required status, and display order for a model version.
- **PRD feature:** FR-2, FR-3, and FR-6.
- **Database tables:** model_features, model_versions.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Success 200 example:**

~~~json
{
  "model_version_id": 14,
  "schema_version": "1",
  "items": [
    {
      "feature_key": "age_years",
      "display_label": "Age",
      "data_type": "integer",
      "unit": "years",
      "required": true,
      "minimum_value": 18,
      "maximum_value": 120,
      "allowed_values": [],
      "description": "Enter age in years.",
      "display_order": 1
    }
  ]
}
~~~

- **Errors:** 400 INVALID_ID; 404 MODEL_NOT_FOUND; 409 MODEL_NOT_PUBLISHED; 429 RATE_LIMITED; 500 INTERNAL_ERROR.

### 4.3 Dataset provenance

#### GET /api/v1/datasets

- **Purpose:** Search documented dataset provenance visible through released model versions.
- **PRD feature:** FR-6 and dataset provenance/evaluator requirements.
- **Database tables:** datasets, model_dataset_usage, model_versions.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Query:** limit, offset; q searches dataset_name/source_name; provenance_status=documented|restricted; model_version_id; sort=dataset_name|source_name; order=asc|desc.
- **Success 200 example:**

~~~json
{
  "items": [
    {
      "dataset_id": 8,
      "dataset_name": "Dataset name as documented",
      "dataset_version": "Version as documented",
      "source_name": "Source as documented",
      "source_url": null,
      "license_name": null,
      "provenance_status": "documented",
      "usage": [{"model_version_id": 14, "usage_role": "training"}]
    }
  ],
  "page": {"limit": 25, "offset": 0, "total": 1}
}
~~~

- **Errors:** 400 INVALID_QUERY; 429 RATE_LIMITED; 500 INTERNAL_ERROR.

#### GET /api/v1/datasets/{dataset_id}

- **Purpose:** Read one dataset provenance record and its released-model usage.
- **PRD feature:** FR-6 and dataset provenance requirements.
- **Database tables:** datasets, model_dataset_usage, model_versions.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Success 200 example:**

~~~json
{
  "dataset_id": 8,
  "dataset_name": "Dataset name as documented",
  "dataset_version": "Version as documented",
  "source_name": "Source as documented",
  "source_url": null,
  "license_name": null,
  "access_notes": "Access conditions as documented.",
  "cohort_description": "Population and setting as documented.",
  "collection_start": null,
  "collection_end": null,
  "record_count": null,
  "provenance_status": "documented",
  "model_usage": [{"model_version_id": 14, "usage_role": "training", "record_count_used": null}]
}
~~~

- **Errors:** 400 INVALID_ID; 404 DATASET_NOT_FOUND; 429 RATE_LIMITED; 500 INTERNAL_ERROR.

### 4.4 Evaluation and release status

#### GET /api/v1/models/{model_version_id}/evaluations

- **Purpose:** Return evaluation stages, cohort counts, measured metrics, and available uncertainty/calibration detail.
- **PRD feature:** FR-4 and FR-6; evaluation reporting requirements.
- **Database tables:** model_evaluations, evaluation_class_counts, evaluation_metrics, model_versions.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Query:** stage=validation|internal_test|external_test|calibration; limit, offset; sort=evaluated_at|evaluation_stage; order=asc|desc.
- **Success 200 example:**

~~~json
{
  "model_version_id": 14,
  "items": [
    {
      "evaluation_id": 32,
      "evaluation_stage": "internal_test",
      "evaluation_label": "Held-out test cohort",
      "sample_count": 200,
      "class_counts": [{"class_label": "negative", "sample_count": 120}, {"class_label": "positive", "sample_count": 80}],
      "split_seed": 42,
      "split_description": "Split protocol as documented.",
      "external_validation": false,
      "metrics": [
        {"metric_key": "accuracy", "metric_value": 0.82, "class_label": null, "lower_bound": null, "upper_bound": null}
      ],
      "uncertainty_method": null,
      "evaluated_at": "2026-10-15T08:00:00Z"
    }
  ],
  "page": {"limit": 25, "offset": 0, "total": 1}
}
~~~

- **Errors:** 400 INVALID_ID_OR_QUERY; 404 MODEL_NOT_FOUND; 429 RATE_LIMITED; 500 INTERNAL_ERROR.

#### GET /api/v1/models/{model_version_id}/release-status

- **Purpose:** Return whether the version is published/available and the latest approved or blocking release decision; does not expose draft review details to ordinary app users.
- **PRD feature:** FR-1 module status, lifestyle evidence gate, and release acceptance criteria.
- **Database tables:** model_versions, model_release_reviews, health_domains.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; optional X-Request-ID. No body.
- **Success 200 example:**

~~~json
{
  "model_version_id": 14,
  "domain_key": "diabetes",
  "model_status": "unavailable",
  "prediction_available": false,
  "latest_public_decision": "in_progress",
  "published_at": null
}
~~~

- **Errors:** 400 INVALID_ID; 404 MODEL_NOT_FOUND; 429 RATE_LIMITED; 500 INTERNAL_ERROR.

### 4.5 Transient report extraction

#### POST /api/v1/domains/{domain_key}/report-extractions

- **Purpose:** Parse only an explicitly supported structured report format into candidate values for user review. This endpoint never confirms fields and never predicts.
- **PRD feature:** FR-3.
- **Database tables:** model_features (allowed fields/schema); model_versions (domain/model schema lookup). **No report/extraction table:** request bytes and candidates are transient and must not be persisted.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app.
- **Request headers:** Accept: application/json; Content-Type: multipart/form-data; optional X-Request-ID. Do not manually set the multipart boundary.
- **Request body:** One file field named report.
- **Example request (conceptual):**

~~~http
POST /api/v1/domains/cardiovascular/report-extractions
Accept: application/json
Content-Type: multipart/form-data; boundary=<client-generated>

report: <supported structured report file bytes>
~~~

- **Success 200 example:**

~~~json
{
  "extraction_id": "transient_01J9EXAMPLE",
  "domain_key": "cardiovascular",
  "expires_at": "2026-11-08T11:05:00Z",
  "confirmation_required": true,
  "candidates": [
    {
      "feature_key": "systolic_bp",
      "candidate_value": 120,
      "unit": "mmHg",
      "status": "needs_confirmation"
    },
    {
      "feature_key": "unsupported_field",
      "candidate_value": null,
      "unit": null,
      "status": "unsupported"
    }
  ]
}
~~~

- **Errors:** 400 MALFORMED_UPLOAD_OR_DOMAIN; 404 DOMAIN_NOT_FOUND; 409 DOMAIN_NOT_AVAILABLE; 413 UPLOAD_TOO_LARGE; 415 UNSUPPORTED_MEDIA_TYPE_OR_TEMPLATE; 422 REPORT_UNREADABLE_OR_AMBIGUOUS; 429 RATE_LIMITED; 500 EXTRACTION_FAILED.
- **Privacy:** Do not persist report bytes, parsed text, or candidates. The extraction_id is a short-lived opaque session reference, not a durable resource. A later user confirmation is supplied with the prediction request; there is no PATCH/PUT report endpoint.

### 4.6 Prediction

#### POST /api/v1/domains/{domain_key}/predictions

- **Purpose:** Validate submitted values and run the selected domain's currently published model, returning a transient model output and explanation.
- **PRD feature:** FR-2, FR-4, and FR-5.
- **Database tables:** model_versions and model_features are read to resolve an eligible model and schema. **No predictions/assessments table:** the result and submitted values are not persisted.
- **Authentication:** No for loopback-only local API; read-only database role healthintel_app. No remote deployment is permitted until an HTTP authentication policy is approved.
- **Request headers:** Accept: application/json; Content-Type: application/json; optional X-Request-ID.
- **Request body:** domain-scoped confirmed values, their units, and optional model version pin. For report-derived values, client must explicitly attest that candidates were reviewed. The service still validates the schema/ranges.
- **Example request:**

~~~json
{
  "model_version_id": 14,
  "input_source": "manual",
  "values": {
    "age_years": {"value": 52, "unit": "years"},
    "systolic_bp": {"value": 120, "unit": "mmHg"}
  },
  "report_values_confirmed": false
}
~~~

- **Success 200 example:**

~~~json
{
  "prediction_id": "transient_01J9PREDICTION",
  "domain_key": "cardiovascular",
  "model": {
    "model_version_id": 14,
    "version": "1.0.0",
    "target_name": "Target as documented",
    "output_kind": "score",
    "threshold_value": null
  },
  "output": {
    "value": 0.73,
    "label": "Model score",
    "probability": false
  },
  "values_used": {
    "age_years": {"value": 52, "unit": "years"},
    "systolic_bp": {"value": 120, "unit": "mmHg"}
  },
  "explanation": {
    "method": "SHAP",
    "scope": "This model output only; not causal.",
    "features": [
      {"feature_key": "age_years", "direction": "increased_model_output", "contribution": 0.08},
      {"feature_key": "systolic_bp", "direction": "decreased_model_output", "contribution": -0.03}
    ]
  },
  "limitations": ["Research estimate; not a diagnosis."],
  "expires_at": "2026-11-08T11:05:00Z"
}
~~~

- **Errors:** 400 MALFORMED_BODY_OR_DOMAIN; 404 DOMAIN_NOT_FOUND_OR_MODEL_NOT_FOUND; 409 MODEL_UNAVAILABLE_OR_EVIDENCE_GATE_BLOCKED; 415 UNSUPPORTED_CONTENT_TYPE; 422 INPUT_VALIDATION_FAILED_OR_CONFIRMATION_REQUIRED; 429 RATE_LIMITED; 500 INFERENCE_OR_EXPLANATION_FAILED; 503 MODEL_ARTIFACT_UNAVAILABLE.
- **Safety:** Output is a score/class unless the model contract declares a calibrated probability. Include probability=true only when output_kind is probability and calibration evidence is approved. Never return treatment advice or a diagnosis. Use a generic error for internal artifact failures; do not disclose filesystem paths or internals.
- **Study comparison:** The local demo API can also return `study_comparison` with a whole-number percentage, a plain-language band, the reference cohort label and size, and the outcome studied. The percentage describes the share of cohort model outputs at or below the example output after grouping in steps of 0.001. It is a score rank, not a personal probability. When a matching aggregate reference is unavailable, this field is null and the original model output remains available in technical details.

## 5. Status code and error catalog

| Status | Meaning | Typical stable codes |
|---|---|---|
| 400 | Malformed path/query/body | INVALID_ID, INVALID_QUERY, MALFORMED_BODY_OR_DOMAIN |
| 404 | Resource absent or not visible to this caller | DOMAIN_NOT_FOUND, MODEL_NOT_FOUND, DATASET_NOT_FOUND |
| 409 | Resource exists but is not in a state that allows the action | MODEL_UNAVAILABLE, MODEL_NOT_PUBLISHED, EVIDENCE_GATE_BLOCKED |
| 413 | Upload exceeds configured limit | UPLOAD_TOO_LARGE |
| 415 | Content type or report template is unsupported | UNSUPPORTED_MEDIA_TYPE_OR_TEMPLATE |
| 422 | Syntactically valid request fails input/semantic validation | INPUT_VALIDATION_FAILED, REPORT_UNREADABLE_OR_AMBIGUOUS, CONFIRMATION_REQUIRED |
| 429 | Rate limit exceeded | RATE_LIMITED; include Retry-After |
| 500 | Unexpected application error | INTERNAL_ERROR, EXTRACTION_FAILED, INFERENCE_OR_EXPLANATION_FAILED |
| 503 | Required model artifact/service is unavailable | MODEL_ARTIFACT_UNAVAILABLE |

All statuses use the standard Problem Details structure in Section 3.

## 6. Contract gaps and implementation notes

1. **No HTTP API in MVP:** ARCHITECTURE.md calls for in-process Streamlit-to-Python services. Do not implement these routes until a separate-process or hosted API is justified.
2. **Prediction persistence mismatch:** PRD supports generating predictions, while DATABASE.md intentionally has no predictions table. The prediction endpoint is transient and reads model metadata only. Adding history or persistence would require a PRD/database/privacy change.
3. **Report persistence mismatch:** PRD supports upload and user-confirmed extraction, while DATABASE.md intentionally has no report table. Extraction is transient and has no durable resource URL.
4. **Authentication gap:** The PRD defines no users, login, or HTTP identity roles. Local-only routes are unauthenticated and loopback-bound; remote exposure is blocked until auth and authorization are designed.
5. **Database tables without public CRUD endpoints:** model_dataset_usage, evaluation_class_counts, evaluation_metrics, and model_release_reviews are exposed only through read-only joined resources. They have no independent public write routes because the PRD does not define catalog administration as an app feature.
6. **Seed examples are illustrative only:** API response examples show shape, not actual Arogya Dristhi model results. Do not present example IDs, datasets, scores, or dates as measured project evidence.
7. **Open model-specific details:** final feature schemas, report templates, accepted file types, model target/output semantics, artifact IDs, and rate limits must be supplied from the actual module contracts before implementation.

This API contract does not authorize adding endpoints or persistence outside the PRD and DATABASE.md. Any proposed endpoint without both a PRD feature and table mapping must be listed as a gap and remain out of scope until those source documents are updated.
