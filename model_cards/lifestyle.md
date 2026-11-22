# Lifestyle Module Model Card

## Status

**Published for health-awareness learning (v2.0.0).** Replaces the gated `v1.1.0` sleep-prediction model (`ROC-AUC 0.5347`) by redefining the standalone lifestyle target to **fair or poor self-rated general health (`HUQ010 >= 4`)** with usual weekday sleep (`SLD012`) as an input alongside physical activity, sedentary time, work hours, smoking, alcohol, and BMI.

## Target and intended use

- **Target:** Fair or poor self-rated general health (`HUQ010` in `{4, 5}` vs. `{1, 2, 3}`) in CDC NHANES adults aged 18+.
- **Meaning:** Cross-sectional self-reported health status classification, not a clinical diagnosis or causal prescription.
- **Intended use:** Educational demonstration of how everyday lifestyle factors associate with self-rated health patterns in NHANES.

## Data and population

- **Development (`NHANES 2017–March 2020`):** 9,683 eligible adults split stratified 75/25 into **7,261 training** (1,771 positive) and **2,422 validation** (591 positive), seed 42.
- **External evaluation (`NHANES 2021–2023`):** 8,150 untouched adults (1,561 positive, 6,589 negative).
- **Population note:** Metrics are unweighted raw NHANES sample estimates for adults aged 18–80.

## Feature contract

Inputs: `age`, `sex`, `bmi`, `sleep_hours_weekday` (`SLD012`), `moderate_min_week` (`log1p`), `vigorous_min_week` (`log1p`), `sedentary_min_day`, `current_smoker`, `alcohol_drinks_week` (`log1p`), and `hours_worked_week`.
`HUQ010` is strictly excluded from inputs.

## Model, calibration, and external evaluation

- **Algorithm:** L2-regularized Logistic Regression (`lambda = 0.0001`), median imputation and StandardScaler fitted strictly on 2017–2020 training data.
- **Calibration & threshold:** Platt scaling (`sigmoid(1.256219 * logit + 0.239154)`) and Youden threshold (`0.22`) fitted strictly on the 2017–2020 validation split.

| NHANES 2021–2023 external measure | Result | 95% bootstrap CI |
|---|---:|---:|
| ROC-AUC | 0.7440 | 0.7307–0.7575 |
| Recall / sensitivity (at 0.22) | 0.6477 | 0.6232–0.6701 |
| Specificity (at 0.22) | 0.7077 | 0.6962–0.7176 |
| Accuracy | 0.6962 | 0.6859–0.7056 |
| Precision | 0.3442 | — |
| F1 | 0.4495 | — |
| Brier score | 0.1358 | 0.1310–0.1404 |

Confusion matrix (n=8,150): TN 4,663; FP 1,926; FN 550; TP 1,011.

Subgroup ROC-AUC: Recorded Female **0.7412** (n=4,495), Recorded Male **0.7474** (n=3,655), Ages 18–44 **0.7296** (n=3,008), Ages 45–64 **0.7706** (n=2,558), Ages 65+ **0.7075** (n=2,584).

## Key limitations

1. Cross-sectional self-reported survey data; associations are non-causal.
2. `hours_worked_week = 0` reflects retirement or health-related non-employment as well as work habits, creating confounding.
3. Sensitivity at threshold `0.22` is lower in younger adults (Ages 18–44 recall 0.3261) and higher in older adults (Ages 65+ recall 0.8593).
4. Reproducibility script: `scripts/train_nhanes_models.ts`.
