# Arogya Dristhi — Database Design

**Status:** Proposed PostgreSQL schema for a future model/evidence catalog.  
**MVP decision:** The PRD and architecture specify no database for the MVP. User-entered health values, uploaded reports, predictions, and explanations remain in local session memory and are not persisted. This schema is for a later release only if persistent model metadata/evaluation storage is justified. It does not add patient accounts, assessment history, or report storage.

## 1. Database choice and boundaries

- **Engine:** PostgreSQL 16 or later, with relational constraints and row-level security (RLS).
- **Purpose:** Catalog domains, dataset provenance, model versions, feature schemas, release decisions, and evaluation results.
- **Not stored:** Direct identifiers, personal health inputs, uploaded reports, per-user predictions, or per-user explanations.
- **Artifact storage:** Model binaries and source datasets stay outside the database in controlled storage; the database stores references and checksums only.
- **MVP:** Do not connect this database from the MVP. Continue to use versioned local manifests/model-card files as described in ARCHITECTURE.md.
- **Conventions:** snake_case names; UTC timestamps use timestamptz. Every table has created_at and updated_at, both NOT NULL DEFAULT now(). A trigger updates updated_at on every update.

The schema does not include a user database or health record persistence table because the PRD specifies no database for health records. Supabase Authentication is integrated exclusively for identity and session gating, storing no user records, health data, reports, predictions, or model explanations in any database.

## 2. Tables and columns

PostgreSQL types and constraints below are normative. Internal IDs use GENERATED ALWAYS AS IDENTITY. Stable domain identifiers use text keys. All tables include:

- created_at timestamptz NOT NULL DEFAULT now()
- updated_at timestamptz NOT NULL DEFAULT now()

An update trigger maintains updated_at for every table.

### 2.1 health_domains

One row per product domain.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| domain_key | text | PK | CHECK domain_key IN ('cardiovascular','diabetes','lifestyle') |
| display_name | text | — | NOT NULL; non-empty |
| description | text | — | NOT NULL |
| status | text | DEFAULT 'in_progress' | CHECK status IN ('in_progress','active','archived'); active means a released module exists |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Do not physically delete domains. Set status to archived when retired. Foreign keys prevent deletion while model versions refer to the domain.

### 2.2 datasets

Dataset provenance catalog only; no raw dataset rows are stored.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| dataset_id | bigint | PK, identity | Internal identifier |
| dataset_name | text | — | NOT NULL; non-empty |
| dataset_version | text | — | NOT NULL; source version or locally assigned version |
| source_name | text | — | NOT NULL; publisher, repository, or owner |
| source_url | text | — | Nullable; must use https when present |
| license_name | text | — | Nullable until verified; do not infer a license |
| access_notes | text | — | Nullable; acquisition/access restrictions |
| cohort_description | text | — | Nullable; population and setting as documented |
| collection_start | date | — | Nullable |
| collection_end | date | — | Nullable; must be >= collection_start if both set |
| record_count | bigint | — | Nullable; if set, >= 0 |
| sha256 | char(64) | — | Nullable; lowercase hexadecimal checksum |
| provenance_status | text | DEFAULT 'unverified' | CHECK in ('unverified','documented','restricted','withdrawn') |
| deleted_at | timestamptz | NULL | Soft delete for mistaken/withdrawn catalog entries; deleted datasets cannot be used for new releases |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Unique constraint: (dataset_name, dataset_version, source_name).

### 2.3 model_versions

Immutable release records. A changed artifact, schema, target, preprocessing, or threshold creates a new version rather than overwriting a published version.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| model_version_id | bigint | PK, identity | Internal identifier |
| domain_key | text | FK → health_domains.domain_key | NOT NULL; ON DELETE RESTRICT |
| version | text | — | NOT NULL; semantic version or equivalent; unique within domain |
| status | text | DEFAULT 'draft' | CHECK in ('draft','validated','published','retired','blocked') |
| target_name | text | — | NOT NULL; plain-language target |
| target_definition | text | — | NOT NULL; label meaning and prediction task |
| positive_class | text | — | Nullable for non-binary tasks |
| eligible_population | text | — | NOT NULL; evaluated/intended population |
| intended_use | text | — | NOT NULL; must describe educational/research scope |
| algorithm_name | text | — | NOT NULL |
| preprocessing_summary | text | — | NOT NULL; fitted preprocessing description |
| threshold_value | numeric(12,8) | — | Nullable; if set, between 0 and 1 |
| output_kind | text | — | NOT NULL; CHECK in ('class','score','probability') |
| probability_calibrated | boolean | DEFAULT false | NOT NULL; probability output cannot be published unless true and supported by evaluation evidence |
| calibration_summary | text | — | Nullable; method/data summary if assessed |
| artifact_uri | text | — | NOT NULL; relative/local or controlled storage URI |
| artifact_sha256 | char(64) | — | NOT NULL; lowercase hexadecimal SHA-256 |
| schema_version | text | — | NOT NULL; binds artifact to feature input schema |
| trained_at | timestamptz | — | Nullable until trained |
| published_at | timestamptz | — | Nullable until published |
| limitations | text | — | NOT NULL; state unavailable evidence explicitly |
| deleted_at | timestamptz | NULL | Soft delete only for accidental drafts; published versions are retired, not deleted |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Constraints: UNIQUE (domain_key, version); threshold is NULL or between 0 and 1; artifact_sha256 matches ^[0-9a-f]{64}$. Published probability constraints are enforced by the release procedure because they depend on related evaluation rows.

### 2.4 model_dataset_usage

Join table recording which dataset a model used and for what purpose.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| model_dataset_usage_id | bigint | PK, identity | Internal identifier |
| model_version_id | bigint | FK → model_versions.model_version_id | NOT NULL; ON DELETE RESTRICT |
| dataset_id | bigint | FK → datasets.dataset_id | NOT NULL; ON DELETE RESTRICT |
| usage_role | text | — | CHECK in ('training','validation','internal_test','external_test','calibration') |
| record_count_used | bigint | — | Nullable; if set, >= 0 |
| cohort_notes | text | — | Nullable; subset and inclusion notes |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Unique constraint: (model_version_id, dataset_id, usage_role).

### 2.5 model_features

Version-specific feature contract shown to users/evaluators. Feature definitions are immutable after publication; changes require a new model version.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| model_feature_id | bigint | PK, identity | Internal identifier |
| model_version_id | bigint | FK → model_versions.model_version_id | NOT NULL; ON DELETE RESTRICT |
| feature_key | text | — | NOT NULL; stable snake_case input key |
| display_label | text | — | NOT NULL; plain-language label |
| data_type | text | — | CHECK in ('integer','number','category','boolean') |
| unit | text | — | Nullable; required for measured numeric fields when applicable |
| required | boolean | DEFAULT true | NOT NULL |
| minimum_value | numeric(16,6) | — | Nullable; numeric inputs only |
| maximum_value | numeric(16,6) | — | Nullable; >= minimum_value when both are set |
| allowed_values | jsonb | DEFAULT '[]'::jsonb | NOT NULL; JSON array for categories/booleans |
| description | text | — | NOT NULL; definition and input guidance |
| display_order | integer | DEFAULT 0 | NOT NULL; >= 0; stable UI ordering |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Unique constraint: (model_version_id, feature_key).

### 2.6 model_evaluations

One row for each model version and evaluation stage/source.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| evaluation_id | bigint | PK, identity | Internal identifier |
| model_version_id | bigint | FK → model_versions.model_version_id | NOT NULL; ON DELETE RESTRICT |
| evaluation_stage | text | — | CHECK in ('train_cv','validation','internal_test','external_test','calibration') |
| evaluation_label | text | — | NOT NULL; documented held-out cohort name |
| sample_count | bigint | — | NOT NULL; > 0 |
| split_seed | integer | — | Nullable; exact seed if applicable |
| split_description | text | — | NOT NULL; split construction/protocol |
| positive_class | text | — | Nullable for multiclass/unspecified tasks |
| uncertainty_method | text | — | Nullable; confidence interval or uncertainty method |
| external_validation | boolean | DEFAULT false | NOT NULL; true only for separately sourced external evaluation |
| evaluated_at | timestamptz | DEFAULT now() | NOT NULL |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Unique constraint: (model_version_id, evaluation_stage, evaluation_label).

### 2.7 evaluation_class_counts

Class counts for an evaluation. Labels are stored as documented and do not imply a clinical meaning.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| evaluation_class_count_id | bigint | PK, identity | Internal identifier |
| evaluation_id | bigint | FK → model_evaluations.evaluation_id | NOT NULL; ON DELETE RESTRICT |
| class_label | text | — | NOT NULL |
| sample_count | bigint | — | NOT NULL; >= 0 |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Unique constraint: (evaluation_id, class_label). Validate at release time that the class-count sum equals the evaluation sample_count.

### 2.8 evaluation_metrics

Typed metric values for each evaluation. Missing metric rows mean not measured/not reported, never zero.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| evaluation_metric_id | bigint | PK, identity | Internal identifier |
| evaluation_id | bigint | FK → model_evaluations.evaluation_id | NOT NULL; ON DELETE RESTRICT |
| metric_key | text | — | CHECK in ('accuracy','precision','recall','sensitivity','specificity','f1','roc_auc','pr_auc','brier_score','log_loss') |
| metric_value | numeric(12,8) | — | NOT NULL; finite; range depends on metric |
| class_label | text | — | Nullable; class-specific metric when set |
| lower_bound | numeric(12,8) | — | Nullable; interval lower bound |
| upper_bound | numeric(12,8) | — | Nullable; interval upper bound |
| metric_notes | text | — | Nullable; averaging convention/calculation details |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Unique constraint: (evaluation_id, metric_key, class_label), with NULLS NOT DISTINCT on PostgreSQL 15+ so an overall metric cannot be duplicated. Bounded metrics (accuracy, precision, recall, sensitivity, specificity, F1, AUCs, Brier score) and their bounds must be within [0,1]; log_loss must be >= 0. Interval lower_bound must not exceed upper_bound.

### 2.9 model_release_reviews

Auditable release-gate decisions for a model version, including the lifestyle evidence gate.

| Column | Type | Key / default | Constraints and meaning |
|---|---|---|---|
| release_review_id | bigint | PK, identity | Internal identifier |
| model_version_id | bigint | FK → model_versions.model_version_id | NOT NULL; ON DELETE RESTRICT |
| decision | text | — | CHECK in ('pending','approved','rejected','withdrawn') |
| reviewer_id | text | — | Nullable for pending; required for final decision |
| decision_rationale | text | — | NOT NULL |
| evidence_checklist | jsonb | DEFAULT '{}'::jsonb | NOT NULL; JSON object, no health records |
| decided_at | timestamptz | — | Required for final decisions |
| created_at | timestamptz | DEFAULT now() | NOT NULL |
| updated_at | timestamptz | DEFAULT now() | NOT NULL; trigger-maintained |

Reviews are append-only in normal operation; create a new review when a decision changes. Publication uses the latest approved review.

## 3. Relationships

- **Health domain 1 → many model versions:** A domain can have multiple independently versioned models; every model version belongs to exactly one domain.
- **Model version many ↔ many dataset:** A version may use separate training, validation, internal-test, external-test, or calibration datasets. A dataset may be reused by multiple versions. model_dataset_usage represents this relationship and its purpose.
- **Model version 1 → many features:** Each version has its own feature schema. A key may recur in another version, but definitions are not implicitly shared.
- **Model version 1 → many evaluations:** A model may have separate validation, internal test, external test, calibration, or training-CV evaluation rows.
- **Evaluation 1 → many class counts:** Each evaluation records its cohort's class distribution.
- **Evaluation 1 → many metrics:** Each evaluation stores only metrics actually measured.
- **Model version 1 → many release reviews:** Approval/rejection history is retained; only the latest approved review supports publication.
- There are **no user, assessment, report, or prediction relationships** because this schema does not persist those records.

## 4. ER diagram

~~~mermaid
erDiagram
    HEALTH_DOMAINS ||--o{ MODEL_VERSIONS : owns
    MODEL_VERSIONS ||--o{ MODEL_DATASET_USAGE : uses
    DATASETS ||--o{ MODEL_DATASET_USAGE : assigned_to
    MODEL_VERSIONS ||--o{ MODEL_FEATURES : defines
    MODEL_VERSIONS ||--o{ MODEL_EVALUATIONS : evaluated_by
    MODEL_EVALUATIONS ||--o{ EVALUATION_CLASS_COUNTS : contains
    MODEL_EVALUATIONS ||--o{ EVALUATION_METRICS : reports
    MODEL_VERSIONS ||--o{ MODEL_RELEASE_REVIEWS : reviewed_in

    HEALTH_DOMAINS {
        text domain_key PK
        text display_name
        text status
        timestamptz created_at
        timestamptz updated_at
    }
    DATASETS {
        bigint dataset_id PK
        text dataset_name
        text dataset_version
        text provenance_status
        timestamptz deleted_at
        timestamptz created_at
        timestamptz updated_at
    }
    MODEL_VERSIONS {
        bigint model_version_id PK
        text domain_key FK
        text version
        text status
        text target_name
        text output_kind
        boolean probability_calibrated
        timestamptz created_at
        timestamptz updated_at
    }
    MODEL_DATASET_USAGE {
        bigint model_dataset_usage_id PK
        bigint model_version_id FK
        bigint dataset_id FK
        text usage_role
        timestamptz created_at
        timestamptz updated_at
    }
    MODEL_FEATURES {
        bigint model_feature_id PK
        bigint model_version_id FK
        text feature_key
        text data_type
        boolean required
        timestamptz created_at
        timestamptz updated_at
    }
    MODEL_EVALUATIONS {
        bigint evaluation_id PK
        bigint model_version_id FK
        text evaluation_stage
        bigint sample_count
        boolean external_validation
        timestamptz created_at
        timestamptz updated_at
    }
    EVALUATION_CLASS_COUNTS {
        bigint evaluation_class_count_id PK
        bigint evaluation_id FK
        text class_label
        bigint sample_count
        timestamptz created_at
        timestamptz updated_at
    }
    EVALUATION_METRICS {
        bigint evaluation_metric_id PK
        bigint evaluation_id FK
        text metric_key
        numeric metric_value
        timestamptz created_at
        timestamptz updated_at
    }
    MODEL_RELEASE_REVIEWS {
        bigint release_review_id PK
        bigint model_version_id FK
        text decision
        text reviewer_id
        timestamptz decided_at
        timestamptz created_at
        timestamptz updated_at
    }
~~~

## 5. Indexes

Primary keys and unique constraints create their own indexes. Add these indexes for expected catalog/evaluator queries:

| Index | Columns / predicate | Supports |
|---|---|---|
| ix_model_versions_domain_status | model_versions(domain_key, status, published_at DESC) | Find a domain's published versions |
| uq_model_versions_domain_version | UNIQUE model_versions(domain_key, version) | Version lookup and duplicate prevention |
| ix_model_versions_published | model_versions(domain_key, published_at DESC) WHERE status='published' AND deleted_at IS NULL | Resolve active model quickly |
| ix_datasets_name_version | UNIQUE datasets(dataset_name, dataset_version, source_name) | Provenance lookup/duplicate prevention |
| ix_datasets_checksum | datasets(sha256) WHERE sha256 IS NOT NULL AND deleted_at IS NULL | Detect duplicate dataset artifacts |
| ix_model_dataset_usage_dataset | model_dataset_usage(dataset_id, usage_role) | Find models using a dataset |
| ix_model_features_display | model_features(model_version_id, display_order, feature_key) | Render inputs in UI order |
| ix_model_evaluations_model_stage | model_evaluations(model_version_id, evaluation_stage, evaluated_at DESC) | Retrieve evaluation results by stage |
| ix_evaluation_metrics_key | evaluation_metrics(metric_key, evaluation_id) | Filter evaluator views by metric |
| ix_release_reviews_latest | model_release_reviews(model_version_id, decided_at DESC) | Resolve latest release decision |

Avoid broad indexes on free-text descriptions or JSONB checklists until measured query needs justify them. There are no indexes on user health data because no such data is stored.

## 6. Row-level security and access rules

PostgreSQL RLS should be enabled when this future database is introduced. This schema contains catalog/evaluation metadata rather than end-user records, so access is role-based rather than patient- or tenant-scoped.

### Roles

- **healthintel_migrator:** schema owner for controlled migrations; never used by the app.
- **healthintel_catalog_admin:** trusted maintainer/evaluator allowed to insert/update catalog records and release reviews.
- **healthintel_app:** runtime role; read-only access to active/published catalog, model features, dataset provenance, evaluations, and release status. No DDL or writes.

### Rules

- Enable and force RLS on all nine tables.
- Runtime role may read non-deleted dataset metadata and published model metadata/evaluations; domain descriptions/status are readable.
- Runtime role may not insert, update, or delete catalog rows or release decisions.
- Catalog admins may maintain catalog records. Published model versions and their evidence should be changed by creating a new version/review rather than overwriting released history.
- Restrict physical DELETE to migration/maintenance procedures. Soft-delete mistaken/withdrawn dataset entries; retire model versions rather than deleting them.
- Do not grant database access to the public. If evaluator pages later become public, expose a read-only view of approved metadata rather than admin credentials.
- PostgreSQL superusers and table owners can bypass RLS unless FORCE ROW LEVEL SECURITY is enabled; never use those roles in the app.

No row-level policy for individual assessments is included because assessments are not persisted. Adding accounts or saved assessments requires a separate privacy/schema review and ownership policies.

## 7. Sample seed data

Only domain taxonomy is seeded. No dataset, model, evaluation metric, or performance value is invented. All domains begin in progress until their real target, provenance, model, and evaluation are documented.

~~~sql
INSERT INTO health_domains
    (domain_key, display_name, description, status)
VALUES
    ('cardiovascular', 'Cardiovascular',
     'Separate cardiovascular model module; target and dataset must be documented before release.',
     'in_progress'),
    ('diabetes', 'Diabetes',
     'Separate diabetes model module; target and dataset must be documented before release.',
     'in_progress'),
    ('lifestyle', 'Lifestyle',
     'Standalone lifestyle outcome and labeled dataset are required before any prediction is available.',
     'in_progress');
~~~

PostgreSQL supplies timestamps through defaults. Do not seed example users, fake reports, placeholder scores, made-up paper metrics, or invented dataset metadata.

## 8. Migration order

Use numbered, forward-only migrations. Run each migration in a transaction where PostgreSQL permits it and record applied versions in a migration ledger.

1. **001_create_schema_and_roles** — create schema, ownership/runtime/admin roles, and migration ledger; grant minimum schema access.
2. **002_create_health_domains** — create health_domains, timestamp trigger function/trigger, constraints, and seed the three domains.
3. **003_create_datasets** — create datasets, checks, soft-delete field, unique constraint, and provenance indexes.
4. **004_create_model_versions** — create model_versions, foreign keys/checks, version indexes, and lifecycle status rules.
5. **005_create_model_dataset_usage** — create dataset/model association and usage-role constraints.
6. **006_create_model_features** — create per-version feature schemas, validation constraints, and display-order index.
7. **007_create_model_evaluations** — create evaluations, class counts, and typed metric tables with their constraints/indexes.
8. **008_create_model_release_reviews** — create review history and latest-review index.
9. **009_enable_rls_and_policies** — enable/force RLS; add runtime read and catalog-admin policies; revoke broad/default privileges.
10. **010_add_release_validation** — add a controlled publication procedure/trigger that checks the evidence gates before publication.

Before publication, the release procedure must verify: the domain is not archived; target, population, intended use, limitations, artifact hash, and feature schema are documented; dataset provenance and usage roles are recorded; held-out evaluation and class counts exist with appropriate required metrics; probabilities have calibration evidence; the latest release review is approved; and the lifestyle standalone outcome/data/target-integrity/leakage-safe evaluation gate is approved. Missing evidence keeps a module unavailable.

## 9. Operational notes

- Store timestamps in UTC and format them for users at presentation time.
- Use parameterized queries and least-privilege credentials. Keep credentials out of source control and logs.
- Back up catalog/evaluation metadata before schema upgrades; model artifacts need separate checksummed versioning and backup.
- Prefer additive migrations. Retire old model versions rather than rewriting published records.
- Database adoption does not authorize storing user-entered health information or uploaded reports; that requires a separate product and privacy decision.
