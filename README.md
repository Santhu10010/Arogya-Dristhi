# Arogya Dristhi — Streamlit edition

A local academic demonstration with independent cardiovascular, diabetes and lifestyle workflows. The Streamlit frontend uses the local FastAPI endpoints and model artifacts. All outputs are uncalibrated demonstration scores.

## Run locally

The bundled dependency versions were verified with Python 3.14 on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m backend.dev_server
```

Open `http://127.0.0.1:8501`. Sign in with a demo email such as `demo@example.test` and the password `demo-access`. The launcher starts the backend on port 8000 and stops it when Streamlit exits. To use other ports, pass `--api-port` or `--port`.

All three models use manual entry with review before estimation. Use the **Model evidence** screen to review cohort limits, evaluation, and release evidence.

The manual-entry forms for all three modules include **Demo Data 1**, **Demo Data 2**, and **Demo Data 3**. Select a preset, review or edit the values, then run the demonstration.

For display only, model scores are grouped into lower (0% to below 34%), middle (34% to below 67%), and higher (67% to 100%) illustrative bands. These arbitrary bands are not calibrated probabilities, health-risk categories, or clinical decision thresholds. Study-comparison percentiles are separate.

The trained model artifacts are kept outside Git. A fresh clone can open the app, but scoring and the full backend tests require trusted copies of these files at the following project-relative paths:

| Module | Model artifact |
| --- | --- |
| Cardiovascular | `artifacts/cardiovascular/v1.0.0/model_pipeline.joblib` |
| Diabetes | `artifacts/diabetes_brfss/v0.3.0_experimental/model_pipeline.joblib` |
| Lifestyle | `artifacts/lifestyle/v3.0.0_candidate/model_pipeline.joblib` |

Keep each accompanying `evaluation_report.json` beside its model if supplied. The application checks model hashes against the manifests in `config/modules/`.

Lifestyle uses the trained NHANES v3.0.0-experimental gradient-boosting model with ten inputs and local SHAP and LIME explanations. The target is fair or poor self-rated general health. Its exploratory historical evaluation had ROC-AUC 0.719 and recall 27.8% at the descriptive 0.5 cutoff. See the [Lifestyle model card](model_cards/lifestyle.md) for the study limits.

The diabetes demonstration uses the same BRFSS v0.3.0-experimental model and evaluation cohorts as the React edition. It models self-reported existing diabetes status. At the 0.5 reporting cutoff, recall was 8.5% in BRFSS 2025 and 7.1% in external NHANES 2005–2006. See the [Diabetes model card](model_cards/diabetes.md) for all cohort metrics and limitations.

The services bind to localhost. Inputs and results are temporary and cleared from Streamlit session state on sign-out.

## Verify the backend

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```
