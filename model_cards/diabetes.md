# Diabetes patterns learning module — model card

## Status

**Experimental academic demonstration only.** This module exposes an
artifact-backed model score for a documented all-adult BRFSS survey cohort.
It does not provide a personal probability, diagnosis, screening result, or
future diabetes-risk prediction.

## Target and intended use

The offline candidate models **self-reported clinician-diagnosed diabetes
status at a BRFSS interview**. It compares `DIABETE4=1` with `DIABETE4=3` and
excludes pregnancy-only, borderline/prediabetes, missing, and refused answers.

Because BRFSS is cross-sectional, the model cannot claim to predict future
onset. Because its fixed reporting threshold has low recall, it is not suitable
for individual classification, screening, referral, reassurance, or public
health advice.

## Data and population

- Development: CDC BRFSS 2021–2022 annual public-use files (853,838 eligible records).
- Candidate selection: stratified 80/20 development split, seed 42.
- Exploratory historical evaluation: BRFSS 2023, 418,492 eligible records.
  This cohort was used earlier in the project, so its evaluation is not a
  pristine final validation. Metrics are unweighted.
- Population: U.S. adult telephone-survey respondents, with source-data
  recorded female and male categories. The survey does not represent every
  adult or every gender identity equally.

## Feature contract

The offline study used age group, recorded sex, BMI, current smoking status,
leisure-time activity, self-rated general health, physically unhealthy days,
and mentally unhealthy days. All are survey features; none establishes a cause
of diabetes.

Diabetes-status questions, diabetes treatment, laboratory glucose, and other
answer-revealing inputs are excluded. They could make a model appear more
accurate by leaking the target.

## Model and evaluation

The active candidate is histogram gradient boosting with median
imputation fitted on training rows. Its frozen
threshold is 0.50 for descriptive cohort reporting and is not a user-facing
cutoff.

| 2023 exploratory measure | Result |
| --- | ---: |
| ROC-AUC | 0.8028 |
| Accuracy | 0.8592 |
| Brier score | 0.1034 |
| Precision at fixed threshold | 0.5451 |
| Recall at fixed threshold | 0.0888 |
| Specificity at fixed threshold | 0.9876 |

The confusion matrix is TN 354,274; FP 4,432; FN 54,476; TP 5,310.
Survey-aware uncertainty, subgroup performance and independent calibration
have not been established for this version.

### Later-year BRFSS 2025 evaluation

The frozen v0.3.0 pipeline and original 0.5 cutoff were applied to
[CDC BRFSS 2025](https://www.cdc.gov/brfss/annual_data/annual_2025.html).
There were 342,539 eligible records (51,827 with recorded diabetes).
Unweighted ROC-AUC was **0.7949**, average precision **0.3832**, and
recall at 0.5 **0.0846** (4,382 of 51,827 recorded cases); specificity was
0.9869. This cohort was previously evaluated for v0.2.0, so this is
same-program temporal evidence, not independent external validation.

Brier score was **0.1092** versus **0.1284** for a constant equal to
the cohort's observed case fraction. Mean score was 0.1476 and the
observed fraction was 0.1513. The ten reliability bins, including sparse
upper bins, are recorded in the aggregate report. No recalibration was
fitted, and neither ranking performance nor Brier score supports
personal probability or screening claims.

### Independent external dataset: NHANES 2005–2006

The frozen BRFSS model was tested without retraining or changing the 0.5
cutoff on **4,886 adults age 20+** from the separately collected
[NHANES 2005–2006 survey](https://wwwn.cdc.gov/Nchs/Nhanes/ContinuousNhanes/Default.aspx?BeginYear=2005).
The diabetes endpoint was self-reported clinician diagnosis
([DIQ010](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2005/DataFiles/DIQ_D.htm),
yes versus no; borderline/unknown responses excluded). The crosswalk uses
screening age and recorded sex, measured BMI, current smoking, past-30-day
moderate or vigorous leisure activity, and the three
[health-status items](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2005/DataFiles/HSQ_D.htm).
The fixed pipeline retained its training-only imputer. No label-derived
fields enter scoring.

| Measure | All eligible | Complete inputs only (sensitivity analysis) |
|---|---:|---:|
| Records | 4,886 | 4,082 |
| ROC-AUC | 0.8083 | 0.8215 |
| Recall at 0.5 | 0.0707 | 0.0734 |

The main analysis identified only **36 of 509** recorded cases and missed
473; specificity was 0.9915, average precision was 0.3104, and Brier
score was 0.0821. The complete-input analysis is not the headline result.
This is an unweighted historical comparison. NHANES measured BMI rather
than using self-reported height and weight, and its activity items were
narrower. It establishes that a separate dataset was evaluated, not that
the output is calibrated, reliable for screening, suitable for present-day
clinical use, or independently reproduced by another team.

Re-run from the React project root with
`python -m training.diabetes_brfss.evaluate_nhanes_2005`. The
versioned aggregate report contains source checksums, missingness, confusion
matrices and reliability bins in
`model_cards/evidence/diabetes_v0.3.0_external_nhanes_2005_2006.json`.

## Cutoff comparison

The frozen v0.3.0 model shared by React and Streamlit was scored on BRFSS 2024 to choose the lowest
cutoff that achieved at least 90% specificity. That cutoff (0.309073)
was applied without adjustment to BRFSS 2025. The 2025 survey was
previously evaluated in this project and was excluded from cutoff selection.

| BRFSS 2025, 342,539 records | Current 0.5 | Comparison 0.309073 |
| --- | ---: | ---: |
| Recall | 8.5% | 39.9% |
| Specificity | 98.7% | 89.8% |
| Precision | 53.5% | 41.0% |
| F1 | 0.146 | 0.404 |
| Recorded cases detected | 4,382 | 20,676 |
| False positives | 3,815 | 29,738 |

ROC-AUC was 0.795 at both cutoffs. This is an unweighted academic
comparison. The live app retains its 0.5 cutoff.

See the [aggregate report](evidence/diabetes_cutoff_comparison.json).
Run the comparison for both checked-out editions from the React project root
with `python -m training.diabetes_brfss.evaluate_cutoffs --streamlit-root "<Streamlit project folder>"`.
Both editions need their registered model files and saved evaluation reports.

## Key limitations

1. BRFSS is self-reported cross-sectional survey data, not a clinical cohort.
2. The endpoint is recorded existing status, not undiagnosed disease or future
   onset.
3. Raw model outputs are not approved personal probabilities.
4. The fixed threshold misses most recorded cases, so it must not be used for
   screening or an individual health decision.
5. The module does not replace clinical assessment or appropriate testing.

## Reproducibility

- Active artifact: `artifacts/diabetes_brfss/v0.3.0_experimental/model_pipeline.joblib`
- SHA-256:
  `c5fac88deb8442e620d1f8b6f45271badb0977f1483ba711510ffffa09ae1782`
- Training and selection in the React checkout: `training/diabetes_brfss/pooled_years.py`
- Evaluation report: `artifacts/diabetes_brfss/v0.3.0_experimental/evaluation_report.json`
- Later-year assessment: `model_cards/evidence/diabetes_v0.3.0_temporal_2025.json`
  (regenerate from the React project root with `python -m training.evaluate_frozen_models`)
- The previous v0.2.0 artifact and its [cutoff comparison](evidence/diabetes_v0.2.0_cutoff_comparison.json) are retained for reference.
