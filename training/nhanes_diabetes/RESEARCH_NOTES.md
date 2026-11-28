# Exploratory diabetes candidate: evidence and publication gaps

The v0.3.0 candidate uses the corrected fasting-eligibility filter, seven
predictors and balanced logistic regression. Its target is concurrent laboratory
status in adults without self-reported diabetes, not future disease incidence.
The candidate is not connected to the application and is not a clinical tool.

Selection and cutoff were informed by development cross-validation. The 30%
holdout was previously exposed during earlier iterations; its reported results
are therefore exploratory even though it is separate from this fit. No fresh
external test was run. The earlier 2017–2020 cohort has also been inspected.

The model has not been calibrated. Balanced class weights change score scale;
the reliability table is descriptive and does not establish calibration.
The model was evaluated without fasting sample weights, strata or PSU adjustment.
Results describe the analytic sample, not the US adult population. The model is
not validated for India or for referral decisions. No study of clinical utility,
prospective performance, harm, human factors, or usability has been completed.

An additional nested-CV exploration (`expanded_experiment.py`) compares
sedentary time, KNN and median imputation, two tuned model families, and a
sigmoid-calibrated balanced logistic model. Metrics pool out-of-fold scores;
different inner-fold selections may place scores on different scales, making
pooled AUC and Brier estimates potentially misleading. Selection across many
experiments further increases optimism. Results are hypotheses for subsequent
evaluation, not a final best model. Additional survey cycles, family history,
survey-weighted analysis and independent calibration reproduction remain open.

For a manuscript, independently review inclusion/exclusion flow, fasting status,
outcome definition, handling of missing values, source hashes and field coding;
use the relevant complex-survey methodology for population inference, including
appropriate variance estimates; prespecify a fresh external validation protocol
and report discrimination, calibration, uncertainty, subgroup performance and
threshold tradeoffs. Document sources and reproducibility in a reporting checklist
such as TRIPOD+AI. A separate investigator and environment should reproduce the
analysis. Publication is not guaranteed.

The code and artifact use Python/scikit-learn serialization; load only trusted
joblib files in an environment with matching dependency versions.
