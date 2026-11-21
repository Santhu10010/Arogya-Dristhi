# All-adult diabetes health-awareness candidate — protocol

## Status

**Research definition in progress.** This is a separate candidate and does not
replace, retrain, or expand the registered `diabetes/v1.0.0` Pima artifact. It
must not be exposed in the app or described as a personal diabetes diagnosis,
probability, or future-risk estimate until every release condition below is met.

## Intended use

An educational health-awareness model for adults represented in the selected
NHANES cycles, including the recorded male and female sex categories. It would
describe how a set of non-laboratory characteristics resembles patterns in the
development data. It is not a screening test, diagnosis, treatment
recommendation, or substitute for clinical testing.

## Proposed prediction task

NHANES is cross-sectional. Therefore this candidate must **not** claim to
forecast future diabetes onset.

The proposed label is potential **undiagnosed** diabetes status at the
examination, following the CDC/NCHS surveillance definition:

- positive: a participant who reports no prior diabetes diagnosis and has
  fasting plasma glucose at least 126 mg/dL or haemoglobin A1C at least 6.5%;
- negative: a participant without a prior diabetes diagnosis who does not meet
  either laboratory criterion;
- population: adults aged 20 years or older with the questionnaire and
  laboratory measurements required to establish this label;
- scope: a model trained on non-laboratory information only.

The final label definition must be rechecked against the published CDC/NCHS
documentation before training. A participant identifier, diabetes-questionnaire
answer, glucose, A1C, insulin, and any derived label field are prohibited model
inputs.

## Candidate user-entered inputs

Inputs must be available without specialist testing and must have identical
definitions in development and external-evaluation cycles:

1. Age (years)
2. Recorded sex category in the source data
3. Height and weight, used only to calculate BMI
4. Waist circumference, only when the user has a documented measurement
5. Blood-pressure measurement or a clearly documented missing state
6. Current smoking status
7. Self-reported sedentary time, only if the user has a reasonable estimate
8. Family history only if a source variable is available, documented, and does
   not encode diagnosis or treatment history

The interface must never require a user to invent a lab value or a
dataset-specific proxy such as the Pima Diabetes Pedigree Function. A person
who already has a diabetes diagnosis is outside this candidate's intended
audience; the interface must say so rather than show a score. Missing
optional values must remain missing and be handled only by the trained pipeline.

Moderate and vigorous activity are not part of the first candidate. Their NHANES
questions are not harmonised between the selected development and external
cycles. They can be reconsidered only after a separately documented
harmonisation review.

## Development and evaluation design

1. Use an official, documented NHANES development cycle and retain a different,
   harmonised cycle for one external evaluation.
2. Freeze the target, input schema, missing-value policy, candidate algorithms,
   threshold policy, and primary metric before model selection.
3. Split before fitting imputation, scaling, feature engineering, calibration,
   or model selection. Do not use any final test or external cohort for tuning.
4. Assess discrimination, calibration, confidence intervals, and subgroup
   results for the recorded male and female source-data categories and relevant
   age groups. Small or unstable groups must be reported as unavailable rather
   than over-interpreted.
5. Conduct an explicit leakage audit and retain it with the artifact report.
6. Require independent review of provenance, target integrity, performance,
   limitations, and the common-person wording before enabling the module.

## Release conditions

The candidate remains unavailable unless all of the following are documented:

- legal data access and exact source-version provenance;
- reproducible data parser and harmonisation checks;
- a frozen target and feature contract with no label leakage;
- a versioned artifact and checksum;
- held-out and external evaluation, including calibration assessment;
- subgroup reporting for recorded sex categories and age groups;
- plain-language limitations and safe out-of-scope behaviour;
- model-card and manifest review that does not alter the existing Pima module.

## Sources to verify during implementation

- CDC/NCHS NHANES 2021–2023 diabetes questionnaire and laboratory files.
- CDC/NCHS documentation for fasting plasma glucose and glycohemoglobin.
- CDC National Diabetes Statistics Report / NCHS Data Brief definitions for
  diagnosed and undiagnosed diabetes.

