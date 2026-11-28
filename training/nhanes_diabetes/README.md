# Reproducible NHANES diabetes candidate

This folder builds a **candidate**, not an automatically released UI model. It
keeps the current Diabetes module unchanged until a maintainer reviews the
generated external evaluation and deliberately promotes the artifact.

Audit warning (2026-11-25): earlier v0.2.0 artifacts and exploratory results
included participants with zero fasting-subsample weights and are invalid for
the documented fasting target. The code now excludes those records. Existing
artifact reports must not be presented as results from the corrected code until
rebuilt, and all test cohorts already inspected remain exploratory. Evaluation
is currently unweighted and does not account for NHANES complex survey design.
`train.py` and `reproduce.py` are temporarily disabled to prevent overwriting
the historical candidate or portraying previously inspected cohorts as fresh.
The exploratory comparison remains available via `explore_models.py`.

The development and previously inspected comparison cycles contain demographic
strata/PSU fields (SDMVSTRA, SDMVPSU) and cycle-specific fasting subsample
weights (WTSAF2YR and WTSAFPRP). Current scripts filter by fasting eligibility
but do not use these weights in model fitting or evaluation and do not compute
survey-design-aware confidence intervals. All reported metrics are unweighted,
conditional on the selected sample, and unsuitable as national estimates.
The participant-flow audit uses sequential file joins; its exclusion counts
are descriptive and depend on the ordering of these joins.

## Predeclared study protocol

| Item | Decision |
| --- | --- |
| Development cohort | NHANES August 2021–August 2023 (`*_L` files) |
| External cohort | NHANES 2017–March 2020 pre-pandemic files (`P_*` files) |
| Population | Participants aged 18+, without self-reported diabetes, with the laboratory values required to assign the target |
| Target | Concurrent laboratory-defined diabetes: fasting plasma glucose >=126 mg/dL **or** HbA1c >=6.5%. This is not future-onset prediction. |
| Excluded from features | Glucose, HbA1c, diabetes diagnosis, diabetes medication, and every label-forming variable |
| Candidate features | Age, recorded sex, BMI, waist circumference, systolic/diastolic blood pressure, and current smoking |
| Internal split | Stratified 70/10/20 train/validation/test, seed 42; preprocessing fits only on training data |
| Selection rule | Select only by validation ROC-AUC from predeclared estimators; report test once after selection |
| External evaluation | Score the frozen selected pipeline on 2017–2020; do not tune against it |

`sedentary_minutes_day` is excluded from this seven-feature candidate pending
review of questionnaire comparability across cycles; PAD680 exists in both.
Earlier results from a smoking-variable coding error and their external results
were inspected, so this candidate's external evaluation is exploratory, not a
previously untouched confirmation. The download script records source URLs,
retrieval time, byte size, and SHA-256
for every public XPT. `train.py` will refuse to run when a required field is
absent or a contract check fails. Raw NHANES files are local-only and must not
be committed.

## Commands

```powershell
python training/nhanes_diabetes/download_data.py
python training/nhanes_diabetes/audit_data.py
python training/nhanes_diabetes/explore_models.py
python training/nhanes_diabetes/candidate_experiment.py
```

Generated artifacts belong under `artifacts/diabetes_nhanes/`; they remain a
candidate until their report is reviewed and a manifest is intentionally
promoted.
The exploratory candidate script refuses to overwrite an existing artifact.
See RESEARCH_NOTES.md for the limitations and remaining manuscript work.
