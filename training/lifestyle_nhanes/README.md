# Lifestyle candidate — self-rated health

The v3.0.0-experimental academic demo uses this trained artifact and retains
the ten inputs from the archived legacy Lifestyle formula.

## Study protocol

- Outcome: NHANES HUQ010 fair/poor (4/5) versus excellent/very good/good (1–3).
  Other responses are excluded. This is contemporaneous reported general
  health, not future disease or a clinical outcome. No HUQ field enters the model.
- Population: exam-eligible NHANES participants aged 18+, with valid target and
  recorded sex. Positive examination weights identify the examination sample;
  results are unweighted descriptive sample metrics.
- Development: 2021–2023. Stratified 70/15/15 split, seed 42.
- Select between regularized logistic regression and histogram gradient
  boosting using validation ROC-AUC. Fit preprocessing inside each pipeline,
  then refit the selected specification on training plus validation.
- Report the internal test and 2017–March 2020 historical comparison once.
  These public cycles were used elsewhere in the project and the prior
  questionnaire differs in physical-activity measurement, so results are
  exploratory and do not establish independently reproduced clinical validity.
- The 0.5 threshold is solely for descriptive cohort metrics. No personal
  classification or referral threshold is approved. Report Brier score and
  equal-width reliability bins; the score remains uncalibrated.
- Features use the legacy schema. Alcohol days/week uses the midpoint of
  NHANES frequency categories; work and sleep hours are top-coded in source.
  Questionnaire skips that explicitly imply zero are recoded to zero.
  Unknown/refused responses and values outside the supported input range are
  missing. Median imputation fits only on the relevant training partition.
- Persist the exact feature contract, source hashes, split membership, software
  versions, metrics, and artifact SHA-256. Preserve the earlier artifacts.

## Official documentation

- [2021–2023 general health](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/HUQ_L.htm)
- [2017–2020 general health](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_HUQ.htm)
- [2021–2023 physical activity](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/PAQ_L.htm)
- [2017–2020 physical activity](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_PAQ.htm)
- [2021–2023 alcohol](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/ALQ_L.htm)
- [2021–2023 occupation](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/OCQ_L.htm)
- [2017–2020 occupation](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_OCQ.htm)
- [2021–2023 sleep](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SLQ_L.htm)
- [2017–2020 sleep](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_SLQ.htm)

Run from the project root:

```powershell
python training/lifestyle_nhanes/train_candidate.py
```

The script saves a versioned artifact and report. The local academic release
review is recorded in `model_cards/lifestyle.md` and the active manifest.

## Independent reproduction

Ask someone outside the development team to run the following from a clean
copy of the project. Give them the registered v3.0.0 candidate folder with
the trusted model artifact, evaluation report and split definitions (the
project excludes these local artifacts from Git). Raw datasets are not needed
in the handoff; this command downloads public CDC files itself.

Use the versions recorded in the evaluation report: Python 3.14.7,
scikit-learn 1.9.1, pandas 3.0.6, NumPy 2.5.3 and joblib 1.6.0.

```powershell
python -m training.lifestyle_nhanes.verify_reproduction --fresh-sources --report lifestyle-reproduction.json
```

The verifier does not write to the active model directory. It compares
source and split checksums, cohort flow, selected model, confusion matrices,
metrics and reliability bins; it records the rebuilt artifact hash. The
reviewer should return that JSON with a dated note identifying the
independent reviewer, what they ran and any discrepancies. A local self-check
alone does not satisfy the release checklist item.
