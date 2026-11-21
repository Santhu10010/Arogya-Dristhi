# BRFSS all-adult diabetes-status academic-demo candidate — protocol

## Status

**Research candidate; not connected to the public app.** This work does not
alter the registered Pima artifact or make a clinical diabetes claim.

## Intended task

The candidate estimates the association between five non-laboratory,
self-reported or survey-recorded characteristics and **self-reported,
clinician-diagnosed diabetes status at a BRFSS interview**. It is not a
future-onset prediction, a diagnosis, a screening test, or a personal
probability.

The adult source population includes BRFSS respondents in the recorded male
and female sex categories. It is a U.S. telephone-survey cohort; it does not
represent every adult or every gender identity.

## Frozen data and feature contract

- Development data: CDC BRFSS 2023 annual public-use file.
- Time-separated evaluation: CDC BRFSS 2024 annual public-use file.
- Positive label: `DIABETE4 = 1` (reported clinician-diagnosed diabetes).
- Negative label: `DIABETE4 = 3` (no reported diabetes).
- Excluded labels: pregnancy-only diabetes, borderline/prediabetes, and
  missing/refused responses.
- Inputs shared unchanged by both annual files: age group, recorded sex,
  BMI category, current smoking status, and leisure-time activity.

`BPHIGH6` is deliberately excluded because it is available in the 2023 file
but absent from the 2024 file. No replacement or inferred mapping is allowed.

## Predeclared training plan

1. Make a stratified 70/10/20 split within 2023 before fitting preprocessing.
2. Fit median imputation and a standardised logistic regression; compare it
   with a depth-four random forest on validation ROC-AUC only.
3. Keep the threshold fixed at 0.50 for descriptive reporting. It is not
   approved for individual classification.
4. Evaluate the selected model once on the 2023 held-out test split and once
   on the untouched 2024 annual file. Do not tune after either evaluation.
5. Report recorded-sex and age-group summaries, raw-score reliability, and
   clear limitations.

## Release gate

The report intentionally leaves this candidate `in_review`. It may replace the
Pima demo only after a separate human review confirms provenance, wording,
calibration, uncertainty analysis, accessibility, and a decision to retire the
Pima-specific UI. Until then, no BRFSS artifact is loaded by the application.

