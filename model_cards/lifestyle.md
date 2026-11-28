# Lifestyle Module Model Card

## Status

The archived v2.0.0 legacy formula is a fixed Python port of the
AI Studio calculation with ten inputs. Its source-reported metrics, including
ROC-AUC 0.7440, are unverified. Only its input schema, limitations and privacy
review are marked complete. The formula does not have a demonstrated matching
training dataset, a trained ML artifact or independently reproduced calibration.

The active v3.0.0-experimental model was trained on NHANES 2021–2023 using the
same ten feature names and a defined fair-or-poor self-rated-health label
(HUQ010). Its internal test ROC-AUC was 0.7663 (n=951). Its historical
2017–March 2020 evaluation yielded ROC-AUC 0.7195, accuracy 0.7597, recall
0.2777, precision 0.5174 and specificity 0.9160 at the descriptive 0.5 cutoff
(n=8,956). Results are unweighted, the activity questionnaires differ across
cycles, and calibration and individual-use claims remain unsupported.
The artifact and its report are under `artifacts/lifestyle/v3.0.0_candidate/`,
with protocol and training code under `training/lifestyle_nhanes/`.

Release review (2026-11-27) approved local academic demonstration. Source and
artifact checksums, distinct split membership, the ten-feature contract and
historical results were verified. The 2021–2023 split used 4,434 training,
950 validation and 951 held-out records, with median imputation fit inside the
training pipeline. The selected gradient-boosting pipeline was refit on the
5,384 development training and validation records. The 2017–March 2020 cohort
was excluded from all fitting and selection.

The app computes SHAP and LIME locally. LIME uses a deterministic reference
sample of inputs from the final fitting partition, excluding participant IDs
and the outcome. App inputs and scores are transient. Subgroup evidence,
survey-design uncertainty and independent reproduction remain unavailable.

**Local reproduction:** An isolated retraining run matched the registered
artifact SHA-256, source hashes, split hash, cohort counts, measured metrics
and reliability bins. See
`model_cards/evidence/lifestyle_v3.0.0_local_rebuild.json`. This was run
within the project, not by an independent reviewer. The
[reviewer instructions](../training/lifestyle_nhanes/README.md#independent-reproduction)
describe how someone outside the project can reproduce it from CDC sources.

## Historical sleep-status candidate (v1.1.0)

The v1.1.0 pipeline is available only as a local academic demonstration of model behavior. External results show weak discrimination and an unfavorable recall/specificity tradeoff; the output is not a reliable individual estimate or health-risk score.

## Target and intended use

- **Target:** Self-reported usual sleep on weekdays/workdays under 7 hours.
- **Development label:** NHANES 2021–2023 `SLD012`; the CDC defines this as usual weekday/workday sleep hours derived from reported sleep and wake times.
- **External label:** NHANES 2013–2014 `SLD010H`; the questionnaire asks usual sleep hours on weekdays/workdays. This is a closely related, separately collected measure, not an identical derivation.
- **Meaning:** Recorded-status classification, not prospective health prognosis and not a general lifestyle-risk score.
- **Population:** Adults aged 18 and older in the respective NHANES cycles. NHANES sample weights were not used; metrics below are raw unweighted sample estimates, not population estimates.
- **Use:** Academic research only. Not a diagnostic device, treatment recommendation, causal claim, or clinical risk score.

## Data and features

Development data comes from CDC/NCHS NHANES 2021–2023. The external evaluation cohort is NHANES 2013–2014. The external cohort contains 6,104 adults with a valid weekday/workday sleep label: 2,294 below 7 hours and 3,810 at least 7 hours.

Inputs are age, sex, self-reported moderate and vigorous leisure activity minutes per week, self-reported sedentary minutes per day, and current cigarette-smoking status. Age is supported from 18 through 80; NHANES top-codes all ages 80 and older as 80. No sleep variable, target, or respondent ID is an input. Unknown, refused, and missing input values are treated as missing and imputed inside the model pipeline. Smoking responses that are unknown or refused remain missing rather than being classified as non-smoker.

CDC documentation: [NHANES 2021–2023 Sleep Disorders](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SLQ_L.htm), [2013–2014 Sleep Disorders](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/SLQ_H.htm), [2013–2014 Physical Activity](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/PAQ_H.htm), [2013–2014 Demographics](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/DEMO_H.htm), and [2013–2014 Smoking](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/SMQ_H.htm).

## v1.1.0 training and evaluation

- **Selected model:** Class-balanced RandomForestClassifier.
- **Model selection:** Three predeclared candidates compared by 5-fold stratified out-of-fold ROC-AUC on the original 70% NHANES 2021–2023 training partition. The F1-optimal threshold (0.4837) was selected from its out-of-fold scores.
- **Final fit:** Original 70% training partition plus the 10% validation partition (6,432 records). The previously used 20% NHANES 2021–2023 test split (1,608 records) was excluded from selection, threshold selection, and fitting.
- **External evaluation:** One evaluation on NHANES 2013–2014 (n=6,104), held out from model selection.
- **Artifact SHA-256:** `a14cc6922b1e7f8b91c420b850664c6744614012d0f2ae7ed19b43ae745290f2`.
- **Preprocessing:** Median imputation and standard scaling are fitted within the leakage-safe pipeline. The output is an uncalibrated model score, not a probability.

At the development-selected threshold of 0.4837, external metrics were:

| Metric | Result | 95% bootstrap CI |
|---|---:|---:|
| Accuracy | 0.6050 | 0.5912–0.6180 |
| Precision | 0.4112 | 0.3750–0.4463 |
| Recall / sensitivity | 0.1181 | 0.1060–0.1320 |
| Specificity | 0.8982 | 0.8884–0.9072 |
| F1 | 0.1835 | 0.1665–0.2029 |
| ROC-AUC | 0.5347 | 0.5202–0.5491 |
| Brier score | 0.2357 | 0.2333–0.2386 |

Confusion matrix: TN 3,422; FP 388; FN 2,023; TP 271. The model misses most short-sleep cases at this operating point, and its ROC-AUC is close to chance. These results do not support an individual-facing prediction.

## Earlier v1.0.0 results

The original 2021–2023 held-out split has already been used and must not be reused for model or threshold selection. At the original 0.5 threshold, its test ROC-AUC was 0.5976 and recall was 0.0059. A one-time evaluation of that v1.0.0 artifact on NHANES 2017–March 2020 also found ROC-AUC 0.5655 and recall 0.0004 at threshold 0.5. Both results show poor transfer and are recorded for context only.

## Release decision and limitations

- **Decision:** Approved only for a local academic model-behavior demonstration; not approved as a reliable individual prediction.
- **Reason:** The independent external evaluation found near-chance ranking and low recall. This weakness is shown prominently in the app, and no health-risk claim is made.
- **Historical behavior:** The v1.1.0 artifact remains stored for research reference.
- Metrics are unweighted and must not be presented as population-weighted estimates.
- The external cycle used a related but not identical sleep measure, which limits direct comparison across cycles.
- The model is not calibrated and does not estimate a personal probability.
- NHANES interview measures are self-reported and may contain recall and reporting error.
