# Arogya Dristhi — Streamlit edition

A local academic demonstration with independent cardiovascular, diabetes and lifestyle workflows. The Streamlit frontend uses the local FastAPI endpoints, model artifacts and report parser. All outputs are uncalibrated demonstration scores.

## Run locally

The bundled dependency versions were verified with Python 3.14 on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m backend.dev_server
```

Open `http://127.0.0.1:8501`. Sign in with a demo email such as `demo@example.test` and the password `demo-access`. The launcher starts the backend on port 8000 and stops it when Streamlit exits. To use other ports, pass `--api-port` or `--port`.

Cardiovascular and diabetes support manual input and reviewed CSV or JSON reports. Lifestyle supports manual input. Use the **Model evidence** screen to review cohort limits, evaluation, and release evidence.

The manual-entry forms for all three modules include **Demo Data 1**, **Demo Data 2**, and **Demo Data 3**. Select a preset, review or edit the values, then run the demonstration.

The trained model artifacts are kept outside Git. A fresh clone can open the app, but scoring and the full backend tests require trusted copies of these files at the following project-relative paths:

| Module | Model artifact |
| --- | --- |
| Cardiovascular | `artifacts/cardiovascular/v1.0.0/model_pipeline.joblib` |
| Diabetes | `artifacts/diabetes_brfss/v0.2.0_candidate/model_pipeline.joblib` |
| Lifestyle | `artifacts/lifestyle/v3.0.0_candidate/model_pipeline.joblib` |

Keep each accompanying `evaluation_report.json` beside its model if supplied. The application checks model hashes against the manifests in `config/modules/`.

Lifestyle uses the trained NHANES v3.0.0-experimental gradient-boosting model with ten inputs and local SHAP and LIME explanations. The target is fair or poor self-rated general health. Its exploratory historical evaluation had ROC-AUC 0.719 and recall 27.8% at the descriptive 0.5 cutoff. See the [Lifestyle model card](model_cards/lifestyle.md) for the study limits.

The diabetes demonstration uses the BRFSS v0.2 research candidate, which remains in review. It models self-reported existing diabetes status, not future onset. At the evaluated 0.5 threshold, recall was approximately 10%; it must not be used for screening or individual health decisions. LIME is unavailable because the candidate has no recorded background sample.

The services bind to localhost. Inputs, uploads, and results are temporary and cleared from Streamlit session state on sign-out.

## Verify the backend

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```
