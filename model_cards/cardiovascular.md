# Cardiovascular Module Model Card & Documentation
# Follows PRD section 6.1, 8, and DESIGN.md / ARCHITECTURE.md

## 1. Intended Use and Target
- **Target Name:** Presence of heart disease (angiographic disease status > 0)
- **Target Definition:** Binary classification indicating significant coronary artery narrowing (> 50 diameter narrowing in at least one major vessel) as determined by coronary angiogram.
- **Positive Class:** Presence of heart disease (angiographic disease status > 0).
- **Eligible Population:** Adult patients presenting for cardiac evaluation at the Cleveland Clinic Foundation.
- **Intended Use:** Educational and research demonstration. Not a diagnostic device, does not provide treatment advice, and must not imply causal relationships.

## 2. Dataset Provenance
- **Source:** UCI Machine Learning Repository — Heart Disease Data (Cleveland database).
- **Version / Date:** Original 1988 release. The exact collection start and end dates for the 1988 Cleveland cohort have not been verified from an authoritative source, so no collection dates are asserted here.
- **License / Access:** CC BY 4.0 via the UCI Machine Learning Repository (UCI-supported attribution retained).
- **Cohort Description:** 303 patient records with 14 clinical and demographic attributes. Missing values present in attribute `ca` (4 rows) and `thal` (3 rows) are imputed safely within training folds.

**Target and population scope:** The target is limited to the Cleveland angiographic cohort — adult patients presenting for cardiac evaluation at the Cleveland Clinic Foundation, with the target defined as significant coronary artery narrowing (> 50% diameter narrowing in at least one major vessel) as determined by coronary angiogram. Results must not be generalized beyond this cohort.

## 3. Features and Preprocessing
- **Age (`age`):** Age in years (integer, 29–77).
- **Sex (`sex`):** Biological sex (1 = male, 0 = female).
- **Chest Pain Type (`cp`):** 1 = typical angina, 2 = atypical angina, 3 = non-anginal pain, 4 = asymptomatic.
- **Resting Blood Pressure (`trestbps`):** Resting blood pressure in mm Hg on admission.
- **Serum Cholesterol (`chol`):** Serum cholesterol in mg/dl.
- **Fasting Blood Sugar (`fbs`):** Fasting blood sugar > 120 mg/dl (1 = true, 0 = false).
- **Resting ECG (`restecg`):** 0 = normal, 1 = ST-T wave abnormality, 2 = left ventricular hypertrophy.
- **Maximum Heart Rate (`thalach`):** Maximum heart rate achieved.
- **Exercise Induced Angina (`exang`):** 1 = yes, 0 = no.
- **Oldpeak (`oldpeak`):** ST depression induced by exercise relative to rest.
- **Slope (`slope`):** Slope of peak exercise ST segment (1 = upsloping, 2 = flat, 3 = downsloping).
- **Major Vessels Colored (`ca`):** Number of major vessels (0–3) colored by fluoroscopy. Local Cleveland file contains values 0–3 only; schema maximum remains 3. Missing values marked as '?'.
- **Thalassemia (`thal`):** 3 = normal, 6 = fixed defect, 7 = reversible defect. Missing values marked as '?'.

**Missing-value policy:** Missing values in `ca` (4 rows) and `thal` (3 rows) are marked as '?' in the source file and read as NaN. These are imputed with the training-fold median inside the pipeline.

**Model selection:**
- Baseline: LogisticRegression (max_iter=1000, random_state=42)
- Candidate: RandomForestClassifier (n_estimators=100, max_depth=5, random_state=42)
- Predeclared validation criterion: higher ROC-AUC on validation set (stratified 10% of training data)
- Selection is made on validation set only; test set (20%) is held out for final evaluation.

**Model selection discrepancy (recorded, not resolved):** A later wider candidate sweep over the same split (validation ROC-AUC as the predeclared criterion) found that `random_forest_depth3` scored a higher validation ROC-AUC (0.9244) than both registered candidates — LogisticRegression (0.9034) and RandomForestClassifier max_depth=5 (0.8908). The registered model (LogisticRegression) has not been changed, and no model or threshold has been chosen using test-set results. This discrepancy is documented here as an open observation for review; the registered model and threshold remain unchanged.

## 4. Evaluation & Performance
- **Status:** Evaluation report generated and approved for academic demonstration (v1.0.0). Module is active and available for educational estimates.
- **Selected Algorithm:** LogisticRegression (selected over RandomForestClassifier via validation ROC-AUC).
- **Artifact SHA-256:** `6c960aa4240570eb726dd38928af50cdb27800a2c7d0af72c63e7ffac228ec74`
- **Split Protocol:** Stratified 70% training ($n=211$), 10% validation ($n=31$), 20% held-out test ($n=61$) with random seed 42.
- **Preprocessing:** Median imputation and feature scaling (StandardScaler) fitted strictly on training folds.
- **Test Metrics ($n=61$):**
  - **Accuracy:** 0.8689 (95% CI: [0.7705, 0.9508])
  - **Precision:** 0.8125 (95% CI: [0.6667, 0.9394])
  - **Recall / Sensitivity:** 0.9286 (95% CI: [0.8182, 1.0000])
  - **Specificity:** 0.8182 (95% CI: [0.6667, 0.9375])
  - **F1 Score:** 0.8667 (95% CI: [0.7600, 0.9474])
  - **ROC-AUC:** 0.9545 (95% CI: [0.8902, 0.9935])
  - **Brier Score:** 0.0924 (95% CI: [0.0523, 0.1398])
- **Subgroup Analysis (Test Set):**
  - **Female ($n=20$):** Accuracy 0.9500, Precision 1.0000, Recall 0.8571, ROC-AUC 1.0000.
  - **Male ($n=41$):** Accuracy 0.8293, Precision 0.7692, Recall 0.9524, ROC-AUC 0.9357.

**Calibration assessment of the frozen model:** The original stratified
split was reproduced against the public [UCI Cleveland data](https://archive.ics.uci.edu/dataset/45/heart+disease).
On the 61-person holdout, Brier score was **0.0924** versus **0.2483** for a
constant equal to the cohort's observed case fraction. Mean score was
0.5262 and the observed fraction was 0.4590. Ten reliability bins are
recorded in `model_cards/evidence/cardiovascular_v1.0.0_calibration.json`
(`python -m training.evaluate_frozen_models`). Several bins contain
very few records. No recalibration was fitted and neither independent
calibration nor clinical validity is established.

## 5. Limitations
- Single-center cohort (Cleveland Clinic) limits generalizability to broader populations.
- Observational dataset; associations are not causal.
- Not a substitute for clinical judgment or diagnostic angiography.
