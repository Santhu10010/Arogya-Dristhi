# Arogya Drishti — React edition

An experimental academic demonstration with three independent, local health-model workflows: cardiovascular, diabetes, and lifestyle. It is intended for learning and evaluation only.

Every output is an **uncalibrated experimental model score**. It is not a diagnosis, personal probability, future-risk estimate, referral recommendation, or a combined health score.

## Architecture

`React + TypeScript (Vite) client -> local Python FastAPI API -> validated local scikit-learn artifacts`

The browser does not contain a prediction formula. FastAPI uses the Python `healthintel` registry, schemas, artifact integrity checks, prediction service, local SHAP/LIME generation, and report parser.

## Run locally

The local development setup was verified on Windows with Python 3.14 and Node.js 24.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
npm ci
npm run dev
```

Open the Vite address printed in the terminal (normally `http://localhost:3000`). Vite forwards `/api` calls to local FastAPI on port 8000.

For the local demo login, use password `demo-access`. Sessions exist only in memory and health inputs are not persisted.

The manual-entry forms include **Demo Data 1**, **Demo Data 2**, and **Demo Data 3** for each module.

Trained model artifacts are kept outside Git. Scoring and the full API tests require trusted copies of the following files at their project-relative paths:

| Module | Model artifact |
| --- | --- |
| Cardiovascular | `artifacts/cardiovascular/v1.0.0/model_pipeline.joblib` |
| Diabetes | `artifacts/diabetes_brfss/v0.3.0_experimental/model_pipeline.joblib` |
| Lifestyle | `artifacts/lifestyle/v3.0.0_candidate/model_pipeline.joblib` |

Keep each accompanying `evaluation_report.json` next to its model for the explanation background and evaluation metadata. The app verifies model hashes against the manifests in `config/modules/`.

## Checks

```powershell
python -m pip install pytest
python -m pytest backend/tests -q
npm run lint
npm run build
```

## Model scope

- **Cardiovascular:** artifact-backed experimental score for its documented Cleveland cohort.
- **Diabetes:** artifact-backed BRFSS experimental score for an all-adult U.S. survey cohort, including recorded female and male categories. Its low fixed-threshold recall makes it unsuitable for screening or individual classification.
- **Lifestyle:** trained NHANES histogram gradient boosting with ten inputs, modeling fair or poor self-rated general health. The historical cohort evaluation had ROC-AUC 0.719 and 27.8% recall at the descriptive 0.5 cutoff.

Do not use any module to make health decisions. See the model cards and in-app limitations before entering values.
