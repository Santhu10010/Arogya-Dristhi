# Diabetes patterns learning module — model card

## Status

**In review; no personal assessment is available.** This module is an
educational demonstration of how a health-data model is developed and
evaluated. It does not provide a personal diabetes score, diagnosis, or future
diabetes-risk prediction.

## Target and intended use

The offline candidate models **self-reported clinician-diagnosed diabetes
status at a BRFSS interview**. It compares `DIABETE4=1` with `DIABETE4=3` and
excludes pregnancy-only, borderline/prediabetes, missing, and refused answers.

Because BRFSS is cross-sectional, the candidate cannot claim to predict future
onset. Because its fixed reporting threshold has low recall, it is not suitable
for individual classification or public health advice.

## Data and population

- Development: CDC BRFSS 2023 annual public-use file.
- Candidate tuning: the unused 2023 training/validation portion only.
- Final external evaluation: untouched CDC BRFSS 2025 annual public-use file,
  342,539 eligible adult records.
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

The selected candidate is regularised logistic regression with median
imputation and standardisation fitted on training rows only. Its frozen
threshold is 0.50 for descriptive cohort reporting and is not a user-facing
cutoff.

| 2025 external measure | Result |
| --- | ---: |
| ROC-AUC (95% CI) | 0.785 (0.783–0.787) |
| Brier score (95% CI) | 0.112 (0.111–0.113) |
| Precision at fixed threshold | 0.487 |
| Recall at fixed threshold | 0.101 |
| Specificity at fixed threshold | 0.981 |

The age-65-plus subgroup had lower ROC-AUC (0.70) than the 18–44 subgroup
(0.80). Recorded-female and recorded-male subgroup ROC-AUC values were 0.78
and 0.79, respectively.

## Key limitations

1. BRFSS is self-reported cross-sectional survey data, not a clinical cohort.
2. The endpoint is recorded existing status, not undiagnosed disease or future
   onset.
3. Raw model outputs are not approved personal probabilities.
4. The fixed threshold misses most recorded cases, so it must not be used for
   screening or an individual health decision.
5. The module does not replace clinical assessment or appropriate testing.

## Reproducibility

- Candidate artifact: `artifacts/diabetes_brfss/v0.2.0_candidate/model_pipeline.joblib`
- SHA-256:
  `b5135fa4f2dfbd8f17dde55779995415b12b5168ad62adc3bf450beb449b4071`
- Protocol: `training/diabetes_brfss/PROTOCOL.md`
- Final evidence review: `training/diabetes_brfss/V0_2_REVIEW.md`
