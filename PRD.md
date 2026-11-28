# Product Requirements Document: Arogya Dristhi

**Status:** Updated from the review of the 15 supplied research papers  
**Product type:** Educational health-awareness prototype for individual learning, with optional technical documentation for evaluator review  
**Approved demonstration platform:** React + TypeScript frontend with a local Python FastAPI backend
**Evidence note:** The literature recommendations below synthesize the supplied 15-paper set. They are not a systematic review of all published work. Paper-level metadata and findings are recorded in the revised presentation and synopsis.

## 1. Product summary

Arogya Dristhi is a small, explainable experimental academic-demo prototype with separate cardiovascular, diabetes, and lifestyle modules. Users enter health information in forms or upload a supported diagnostic report, review any extracted values, and then request an artifact-backed experimental model score. The app presents the values used, model output, an explanation of influential inputs, and the model's data and evaluation limitations.

The product is for individual health-awareness learning. It is not a diagnostic device, does not provide treatment advice, and must not imply that an association shown by a model is causal. Its outputs are not calibrated personal probabilities, future-risk estimates, or referral/triage advice. The three modules are separate: each has its own target, supported inputs, dataset, preprocessing, model, evaluation, and limitations. The MVP does not combine their outputs into one overall health score. Technical evaluation details are available separately so they do not overwhelm the main user journey.

## 2. Problem and rationale

The reviewed studies show useful applications of machine learning and explanation methods for selected disease datasets. They also expose recurring weaknesses relevant to this project: narrow or incompletely described datasets, inconsistent evaluation protocols, limited external validation, sparse calibration and uncertainty reporting, and explanations whose stability or user value is not always tested. The supplied papers do not establish a validated standalone lifestyle-risk prediction task. One paper discusses activity and motivation but its stated framing conflicts with the prediction methods and results.

Arogya Dristhi should make its data provenance and evaluation visible, assess each domain separately, use explanations as descriptions of model behavior rather than causal claims, and define and validate a distinct lifestyle target before presenting that module as a trained prediction system.

## 3. Goals

- Deliver a usable, plain-language prototype for individual users, with optional technical documentation for academic evaluators.
- Cover cardiovascular, diabetes, and lifestyle domains with a clear, consistent basic workflow.
- Use an actual trained ML model in every released prediction module, with a documented dataset and target.
- Accept manual form entry and a constrained diagnostic-report upload flow in which users confirm values before prediction.
- Provide understandable, per-prediction feature explanations and accessible model documentation.
- Make each module's data, evaluation protocol, limitations, and intended use reproducible and inspectable.
- Avoid overstating clinical readiness, accuracy, generalizability, or the meaning of explanations.

## 4. Non-goals for the MVP

- Diagnosis, treatment recommendations, emergency triage, or replacement of professional medical care.
- A unified cross-domain risk score or claims that the three module outputs are clinically integrated.
- Autonomous interpretation of arbitrary report layouts, images, handwritten records, or unsupported lab fields.
- Live clinical deployment, electronic health record integration, clinician workflow integration, or prospective clinical validation.
- Federated learning, differential privacy, machine unlearning, or a claim of regulatory/privacy certification.
- A claim that this project establishes novel medical science or outperforms published models.

## 5. Users and primary use cases

### Individual user

1. Selects a domain and reads what the estimate can and cannot tell them.
2. Enters supported values manually or uploads a supported report.
3. Reviews and edits extracted values, confirms them, and requests an estimate.
4. Sees the output, the values used, explanatory factors, and limitations.

### Academic evaluator

1. Reviews the target definition, data source, cohort description, feature list, preprocessing, model choice, and split protocol for each module.
2. Inspects reported metrics, calibration/uncertainty information where available, and known limitations.
3. Reproduces the documented training/evaluation procedure from project materials, subject to dataset licensing and access.

## 6. MVP scope and module requirements

### 6.1 Cardiovascular module

- Define one explicit prediction target and prediction population before training.
- Use a documented dataset whose features match the form and whose licensing/access terms permit the intended use.
- Keep the cardiovascular model and its preprocessing independent of the diabetes and lifestyle models.
- Show the output only within the target and population for which it was evaluated.
- Document source, cohort size and characteristics, label definition, feature definitions, exclusions, class balance, and known representativeness limits.

### 6.2 Diabetes module

- Define one explicit target (for example, a dataset's recorded diabetes status) and population; do not imply prediction of future onset unless the data support a prospective onset target.
- Document the dataset's population limits. If using the Pima dataset, explicitly disclose its narrow source population and avoid generalizing its results to everyone.
- Keep its preprocessing, model, threshold, and evaluation separate from the other domains.

### 6.3 Lifestyle module — mandatory data/target gate

- Define a standalone lifestyle outcome before selecting features. State whether it is a behavior/status classification or a prospective outcome; do not call a lifestyle feature set a validated “lifestyle risk” model without a corresponding label and evaluation.
- Select and document an appropriate labeled dataset, target provenance, population, collection period, and permitted use. Show that the label is supported by the data and is not derived from the model inputs in a way that leaks the answer.
- Train and evaluate an actual model using the same leakage-safe protocol as the other modules.
- **Release gate:** Do not enable or describe a lifestyle prediction as an ML risk estimate until a defensible target, suitable labeled data, and its evaluation are documented. If these are not available, show the module as “research definition in progress” and do not display a numeric lifestyle risk score. Do not silently substitute a hand-written rule or an unvalidated proxy.

### 6.4 Separate module contracts

For all three modules, maintain a versioned contract containing: intended use, target and positive-class meaning, eligible population, required and optional inputs, accepted units/ranges, missing-value policy, dataset source/version, feature provenance, preprocessing steps, model/version, decision threshold, evaluation results, explanation method, known limitations, and model/data date. A module must fail safely when required inputs are absent, invalid, or outside its supported scope.

## 7. Functional requirements

### FR-1: Domain selection and information

The home screen explains the product's educational/research purpose, lets the user choose a domain, and provides a concise description of required inputs, intended population, model status, and limitations before data entry.

### FR-2: Manual input

- Provide clear labels, units, allowed ranges, and validation for each supported feature.
- Indicate required and optional fields and explain when missing values prevent a prediction.
- Reject impossible or unsupported values with a correction message; do not silently coerce units or values.
- Show a review summary before prediction.

### FR-3: Diagnostic report upload

- Accept only documented file types and supported, structured report layouts/fields in the MVP.
- Extract candidate values only from supported content; show each value with its field name and unit for user review.
- Require explicit user confirmation (and allow editing) before any extracted value reaches a model.
- If a field is ambiguous, unsupported, missing, or has an uncertain unit, leave it unset and ask the user to enter/confirm it manually.
- Do not infer diagnoses or clinical meaning from the whole report. No arbitrary-report OCR interpretation is in MVP scope.

### FR-4: Prediction and result presentation

- Run only the selected module's versioned preprocessing and model.
- State the target in plain language and indicate the model version/date and supported population.
- Display a probability only if its meaning is defined and calibration has been evaluated; otherwise label the output as a model score/classification, not a personal probability.
- If a threshold is used, disclose it and explain that it is a model operating choice, not a clinical cutoff.
- Show the exact input values used, the model output, an explanation, key limitations, and a clear non-diagnostic notice together.
- Do not imply that a high/low estimate confirms or excludes disease. Do not provide treatment recommendations.
- Handle missing/out-of-scope inputs by asking for correction or declining to estimate, rather than inventing a value.

### FR-5: Explanations

- Use SHAP as the primary tabular-model explanation method where compatible with the selected model.
- Show which inputs pushed this model's result higher or lower in accessible language and make the direction/context clear.
- Provide a global feature-importance view for evaluators, with the method and scope labeled.
- Evaluate explanation stability under small valid input perturbations where feasible and document known limitations.
- Describe explanations as a summary of model behavior, not causal effects, medical reasoning, or proof that changing a feature changes health risk.
- LIME may be added as a secondary comparison only if the method is documented and its variability is communicated; it is not required for the MVP.

### FR-6: Evaluator-facing model information

Provide an “About this model” view for each module with target, dataset, cohort, feature list, preprocessing, split design, model and threshold, metrics, calibration results if available, explanation method, known limitations, and intended-use statement. Clearly distinguish paper-reported results in the literature from Arogya Dristhi's own measured results.

### FR-7: Data handling

- Minimize collection and retention of personal data and uploaded reports.
- Do not retain uploaded reports or identifiable inputs beyond the active workflow by default. If persistence is later introduced, explain what is stored, for how long, and how users can delete it.
- Do not send health data to external services in the MVP unless explicitly documented and required; any such integration requires a separate privacy review and clear user notice.
- Do not claim HIPAA, GDPR, or other regulatory compliance without a documented assessment.

## 8. Data and model development requirements

1. **Dataset provenance:** Record the source, version/date, license/access terms, inclusion/exclusion criteria, label definition, collection setting, cohort demographics where available, missingness, and known selection biases.
2. **Target integrity:** Confirm that labels match the intended prediction task and that inputs do not contain direct/indirect leakage of the label or future information.
3. **Leakage-safe evaluation:** Split records before fitting any preprocessing, imputation, scaling, feature selection, or resampling. Fit those steps only on training data. Keep people, repeated records, and overlapping source records together where identifiers or provenance allow.
4. **Evaluation design:** Use a documented train/validation/test protocol suitable to the data, stratified where appropriate. Use cross-validation within training data for model selection when useful. Reserve the test set for final evaluation. Record split seed and class counts per split. Where possible, use an external source/population as an additional generalizability check.
5. **Model selection:** Compare a simple, interpretable baseline (such as logistic regression where appropriate) with a small number of suitable tabular models. Select by a predeclared validation criterion that reflects the task, not by test-set performance. Report model and threshold selection rationale.
6. **Required reporting:** Report sample counts, class balance, confusion matrix, accuracy, precision, recall/sensitivity, specificity, F1, and ROC-AUC when appropriate. Include confidence intervals or uncertainty estimates where feasible. Do not compare metrics across papers as if datasets, labels, and protocols were equivalent.
7. **Probability quality:** If the interface displays probabilities, assess calibration (for example, Brier score and reliability plot) and document calibration method and data. Otherwise show a clearly named model score or class without calling it a probability.
8. **Subgroups and limits:** Report subgroup performance for relevant groups when the dataset supports it and it is appropriate to do so. Explicitly state when subgroup evidence is unavailable. Do not imply generalizability beyond the evaluated data.
9. **Reproducibility:** Store training configuration, code/data version identifiers, random seeds, feature schema, model artifact version, and a concise model card. Do not store copies of restricted datasets in public artifacts.

## 9. Non-functional requirements

- **Practicality:** A user can run the prototype locally using a documented Python environment and a small number of steps.
- **Reliability:** Invalid input, unsupported files, unavailable model artifacts, and extraction failures produce understandable errors without fabricated results.
- **Privacy:** Temporary report/input handling is minimized; the app clearly describes any persistence or external processing.
- **Usability:** Units and terms are understandable to a non-specialist; technical detail is available to evaluators without overwhelming the prediction flow.
- **Accessibility:** Use readable contrast, keyboard-operable controls, descriptive labels, and text alternatives for charts.
- **Reproducibility:** The same model version and input should produce the same output, subject to documented nondeterministic components.
- **Maintainability:** Keep each module's data pipeline and model configuration isolated so a change to one does not silently alter another.

## 10. Success criteria and acceptance conditions

The MVP is ready for academic demonstration only when all of the following are true:

- Cardiovascular and diabetes modules each have documented targets, traceable datasets, leakage-safe held-out evaluations, and visible limitations.
- The lifestyle module has a separately justified target and suitable labeled data, and passes the same evaluation requirements; otherwise it is visibly marked as in progress and offers no numeric risk prediction.
- No combined health score is shown.
- Every shown output names the target, displays the values actually used, and includes an appropriate model explanation and non-diagnostic limitation.
- Any probability displayed has documented calibration evaluation; otherwise the display calls it a score/classification.
- Uploaded report values are user-confirmed before prediction, and unsupported or uncertain values are not silently used.
- Evaluators can inspect dataset provenance, split protocol, metrics, model version, explanation method, and known limitations for each active module.
- The app does not represent paper-reported performance as an Arogya Dristhi result and makes no unsupported claim of clinical validation, broad generalizability, or regulatory compliance.

## 11. Risks and mitigations

| Risk | Mitigation / release condition |
|---|---|
| No suitable lifestyle dataset or defensible target is available | Treat this as a blocking dependency for lifestyle predictions. Keep the module informational/in progress until the target and evidence are established. |
| Benchmark scores do not generalize to intended users | Describe the evaluated population, avoid broad claims, and seek external validation before expanding intended use. |
| Data leakage inflates results | Split first, fit all transformations inside training folds, audit feature/label provenance, and preserve an untouched test set. |
| A model probability is poorly calibrated | Do not call the output a probability until calibration has been assessed; communicate uncertainty and limitations. |
| Feature explanations are mistaken for causality | Label them as model-behavior explanations and avoid advice about changing features to alter risk. |
| Report parsing produces wrong values or units | Limit supported formats, require review/edit/confirmation, and exclude uncertain fields. |
| Users treat a research estimate as diagnosis | Keep intended-use language visible on input/result screens and avoid diagnosis/treatment language. |
| Data handling expectations are unclear | Minimize retention, document local/session behavior, and do not claim compliance without review. Supabase Authentication is integrated exclusively for researcher identity and session access (email/password over HTTPS); health inputs, reports, predictions, and model explanations are never sent to Supabase or remote storage. |

## 12. Release sequencing

### MVP

- Streamlit interface with the three domain entry points.
- Manual entry for supported features.
- Structured/supported report upload with user-confirmed values.
- Separate trained and versioned models for modules that pass their data/target gates.
- SHAP explanations where compatible, evaluator-facing model cards, and transparent evaluation reporting.
- Safe “in progress” state for any module that has not passed its evidence gate.

### Later, subject to evidence and review

- OCR for a broader set of report formats and more automated field mapping.
- External and prospective validation on representative populations.
- User studies for explanation comprehension and report workflow usability.
- Subgroup calibration/fairness analysis with suitable data.
- Clinician workflow integration or multi-site deployment.
- Federated learning, privacy-preserving training, or machine unlearning only with a concrete threat model, implementation, and evaluation.

## 13. Open decisions / unverified details

- The literature set does not determine the final dataset, target definition, feature schema, model algorithm, or operating threshold for any module; these must be selected and justified during implementation.
- A defensible lifestyle target and labeled dataset have not been identified by the supplied-paper review. The lifestyle ML module therefore remains gated.
- The supplied literature review did not independently verify all paper metadata against publisher databases or reproduce reported results.
- Supported diagnostic report templates, accepted file types, and extraction method remain implementation decisions. Arbitrary report OCR is outside MVP scope.
- Hosting, persistence, authentication, and deployment environment have not been selected; the MVP assumes a practical local Streamlit prototype and must document any deviation.
- Dataset licensing, privacy terms, and permission for redistribution must be checked for each chosen dataset before inclusion.

## 14. Source documents

This PRD reflects a bounded synthesis of the 15 supplied papers, summarized in the revised presentation and synopsis. The literature-based gaps should not be represented as a complete systematic review.
