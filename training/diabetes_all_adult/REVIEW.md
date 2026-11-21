# All-adult diabetes candidate — first offline review

## Decision

**Do not enable this candidate in the application.** It remains a research
artifact only. The registered historical Pima module and its public interface
were not changed.

## What was evaluated

- Development cohort: CDC/NCHS NHANES August 2021–August 2023; 2,490 eligible
  adults, including 169 positive laboratory-defined undiagnosed-diabetes labels.
- External cohort: CDC/NCHS NHANES 2017–March 2020 pre-pandemic; 3,179 eligible
  adults, including 317 positive labels.
- Inputs: age, recorded sex category, BMI, waist circumference, mean systolic
  and diastolic blood pressure, current smoking status, and sedentary minutes.
- Prohibited inputs: diabetes-history response, glucose, A1C, insulin,
  participant ID, and all derived-label fields.
- Selection: logistic regression and a depth-4 random forest were predeclared;
  the random forest was selected only by validation ROC-AUC.

## Results

| Evaluation | ROC-AUC | Brier score | Precision at 0.5 | Recall at 0.5 | Specificity at 0.5 |
|---|---:|---:|---:|---:|---:|
| Internal held-out test | 0.751 | 0.184 | 0.144 | 0.647 | 0.718 |
| External 2017–2020 cohort | 0.749 | 0.178 | 0.204 | 0.637 | 0.725 |

The external ROC-AUC confidence interval was 0.724–0.773. The external
precision confidence interval was 0.181–0.231. The descriptive reliability
table also showed scores materially higher than observed outcome rates, so the
raw model output is not approved as a probability.

## Why release is blocked

1. At the predeclared 0.5 descriptive threshold, roughly four out of five
   external positive flags are false positives.
2. The raw scores are not calibrated; they cannot be shown as probabilities.
3. This cross-sectional label identifies a survey-defined current status, not
   future diabetes risk or a diagnosis.
4. Although results are reported by recorded sex category, this alone is not
   enough evidence for a common-person health tool.

## Permitted next work

- Independently review the target and harmonisation decisions.
- Consider predeclared recalibration and threshold-policy research using data
  that has not been used for the current candidate's evaluation.
- Seek a suitable prospective, inclusive dataset if the intended claim is
  future risk rather than health-awareness education.

Do not tune this candidate against the recorded external cohort and do not add
it to the app, manifest, or public model cards.
