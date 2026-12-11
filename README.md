# Arogya Dristhi

### Explore how health-data models work—and where their limits lie.

Arogya Dristhi is a local academic demonstration that brings three independent machine-learning models into one interface. Explore a cardiovascular model, a diabetes-status model, and a lifestyle model; review the information each uses; and see how a model produces and explains its output.

The project is built with **Streamlit**, **FastAPI**, and Python. It is designed for learning and project demonstrations, with fictional examples available so you can explore without entering personal health information.

> **For education only.** The displayed percentages are uncalibrated experimental model scores, not personal probabilities, diagnoses, future-risk estimates, or advice about when to seek care. They must not be used to make medical decisions.

## Explore the models

Each model answers a different question using a different study population. Their scores are kept separate and should not be compared or combined.

| Module | What the model studies | Dataset |
| --- | --- | --- |
| **Cardiovascular** | Recorded coronary artery disease in a group of patients evaluated for heart disease | Cleveland heart-disease cohort |
| **Diabetes** | Self-reported existing clinician-diagnosed diabetes among adult survey respondents | BRFSS |
| **Lifestyle** | Fair or poor self-rated general health among adult survey respondents | NHANES |

These models describe patterns in their respective study data. They do not establish causes, predict future disease, or necessarily apply to a visitor. The diabetes model is not a prediction of future onset, and the lifestyle model concerns self-rated general health rather than a disease diagnosis.

### What you can do

- **Try fictional demo data** or enter supported values manually, then review them before running a model.
- **Explore explanations** with SHAP and LIME where supported. These describe model behavior, not causes.
- **Review model evidence** for the study population, evaluation results, and limitations.
- **See illustrative score bands:** lower (0% to below 34%), middle (34% to below 67%), and higher (67% to 100%). These are display ranges, not validated risk categories or clinical thresholds.
- **Explore screening guidance and fictional examples** separately from the model scores. The app does not calculate a combined health score.

## Getting started

### What you need

- Windows and Python **3.14** for the environment used to verify the bundled dependency versions.
- The three model artifacts and their accompanying evaluation reports. **These files are excluded from Git**, so a fresh clone does not include them. See [Model files](#model-files) below before attempting a prediction.

### Install and run on Windows

Open PowerShell in the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m backend.dev_server
```

Open **http://127.0.0.1:8501**. For the local demo sign-in, enter an email such as `demo@example.test` and the password `demo-access`.

The launcher starts Streamlit on port **8501** and the local FastAPI service on port **8000**. It stops the API when Streamlit exits. To use different ports:

```powershell
.\.venv\Scripts\python.exe -m backend.dev_server --port 8502 --api-port 8001
```

Then open **http://127.0.0.1:8502**. Both services bind to localhost.

### Try a model

1. Sign in to the local demo and select a model.
2. Choose **Demo Data 1**, **Demo Data 2**, or **Demo Data 3**, or enter supported values.
3. Review the values and run the demonstration.
4. Read the model's study outcome and limitations alongside its score and available explanations.

## Model files

The trained artifacts are not included in this repository. Obtain trusted copies from the project maintainers and place them at these paths:

| Module | Model file |
| --- | --- |
| Cardiovascular | `artifacts/cardiovascular/v1.0.0/model_pipeline.joblib` |
| Diabetes | `artifacts/diabetes_brfss/v0.3.0_experimental/model_pipeline.joblib` |
| Lifestyle | `artifacts/lifestyle/v3.0.0_candidate/model_pipeline.joblib` |

Keep each accompanying `evaluation_report.json` beside its model if supplied. The application checks model hashes against the manifests in `config/modules/`. A fresh clone can open the app, but scoring and the full backend tests require the artifacts. Only load model files from a trusted source.

## Understand the results

The score shown by a model is an **experimental output on a 0–100% scale**. It is not a validated personal chance of having a condition. The lower, middle, and higher bands only show where the score falls on that scale.

When a reference cohort is available, the app can also show a **study-comparison percentage**: the approximate proportion of that cohort's model scores at or below the displayed score. It is separate from the model score and is not a personal probability.

The evidence matters as much as the output. For example, the diabetes model's recall at the reported 0.5 cutoff was approximately **8.5% on BRFSS 2025** and **7.1% on NHANES 2005–2006**. The lifestyle model's historical NHANES evaluation was exploratory. Read the model cards before interpreting any result:

- [Cardiovascular model card](model_cards/cardiovascular.md)
- [Diabetes model card](model_cards/diabetes.md)
- [Lifestyle model card](model_cards/lifestyle.md)

## How it works

```text
Streamlit interface
    ↓  enter or select and review values
Local FastAPI service
    ↓  validate inputs and load the selected model
Separate cardiovascular / diabetes / lifestyle pipeline
    ↓
Experimental score + available explanations + limitations
```

Each domain has its own input schema, preprocessing, model, target, and evidence. There is no combined model score. Inputs and results are held in the local session and cleared from Streamlit session state on sign-out.

## Run the backend tests

With the environment and trusted model artifacts in place:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

The tests check software behavior; passing them does not establish clinical validity.

## Troubleshooting

**A port is already in use.** Stop the other application using the port, or choose different ports with `--port` and `--api-port` as shown above.

**A model is unavailable or a prediction fails after cloning.** Check that the correct trusted model and evaluation report are present at the paths in [Model files](#model-files), and that they match the configured manifest.

**I want to use real health information.** This is an academic demo and its scores are not suitable for personal health decisions. Use fictional examples to explore the workflow.

## Project documentation

- [Product requirements](PRD.md) · [Design](DESIGN.md) · [Architecture](ARCHITECTURE.md) · [API](API.md)
- [Model cards](model_cards/) and [model configuration](config/modules/)
- [Academic paper](Arogya_Drishti_IEEE_Paper_Architecture_Updated.docx)

---

Built as an academic project by the Arogya Dristhi team at Global Academy of Technology, Bengaluru.
