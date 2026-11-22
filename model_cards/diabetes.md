# Diabetes patterns module — model card

## Status

**Published for health-awareness learning (v1.0.0).** Replaces the gated `v0.2.0-candidate` BRFSS survey-only model with a non-laboratory NHANES glycemic-elevation model trained on `NHANES 2017–March 2020` and externally evaluated on untouched `NHANES 2021–2023`. It is not a diagnostic device and does not replace laboratory HbA1c or glucose testing.

## Target and intended use

- **Target:** Laboratory glycohemoglobin `LBXGH >= 6.5%` (diabetes-range HbA1c) among CDC NHANES adults aged 18+.
- **Meaning:** Cross-sectional prevalence of elevated HbA1c at examination; not future diabetes onset and not a clinical diagnosis.
- **Intended use:** Educational demonstration of how non-laboratory demographics, anthropometrics, blood pressure, general health, activity, and smoking correlate with elevated HbA1c in NHANES.

## Data and population

- **Development (`NHANES 2017–March 2020`):** 8,464 eligible adults split stratified 75/25 into **6,348 training** (879 positive) and **2,116 validation** (293 positive), seed 42.
- **External evaluation (`NHANES 2021–2023`):** 6,002 untouched adults (721 positive, 5,281 negative).
- **Population note:** Metrics are unweighted raw NHANES sample estimates for U.S. adults aged 18–80 (80+ top-coded at 80).

## Feature contract (zero laboratory leakage)

Inputs: `age`, `sex`, `bmi`, `waist_cm`, `systolic_bp`, `hypertension_history`, `general_health`, `mvpa_min_week` (log1p-transformed), and `current_smoker`.
All laboratory glucose, HbA1c, insulin, and diabetes-medication/diagnosis questionnaire items (`DIQ*`) are excluded from inputs to prevent target leakage.

## Model, calibration, and external evaluation

- **Algorithm:** L2-regularized Logistic Regression (`lambda = 0.0001`), median imputation and StandardScaler fitted strictly on 2017–2020 training data.
- **Calibration & threshold:** Platt scaling (`sigmoid(0.911846 * logit - 0.133287)`) and Youden operating threshold (`0.11`) fitted strictly on the 2017–2020 validation split.

| NHANES 2021–2023 external measure | Result | 95% bootstrap CI |
|---|---:|---:|
| ROC-AUC | 0.8033 | 0.7903–0.8189 |
| Recall / sensitivity (at 0.11) | 0.8571 | 0.8329–0.8826 |
| Specificity (at 0.11) | 0.5989 | 0.5867–0.6112 |
| Accuracy | 0.6300 | 0.6188–0.6406 |
| Precision | 0.2259 | — |
| F1 | 0.3575 | — |
| Brier score | 0.0919 | 0.0871–0.0970 |

Confusion matrix (n=6,002): TN 3,163; FP 2,118; FN 103; TP 618.

Subgroup ROC-AUC: Recorded Female **0.8147** (n=3,296), Recorded Male **0.7865** (n=2,706), Ages 18–44 **0.8466** (n=2,119), Ages 45–64 **0.7605** (n=1,975), Ages 65+ **0.7291** (n=1,908).

## Key limitations

1. Cross-sectional exam prevalence, not prospective incidence.
2. High-sensitivity Youden threshold (`0.11`) produces substantial false positives (precision 0.2259).
3. Unweighted sample estimates; not clinically validated outside NHANES.
4. Reproducibility script: `scripts/train_nhanes_models.ts`.
