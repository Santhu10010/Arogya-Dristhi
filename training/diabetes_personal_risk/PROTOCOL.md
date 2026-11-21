# All-adult personal diabetes-risk candidate — protocol

## Status

**Not started: approved longitudinal data are required.** This protocol does
not activate a personal score in Arogya Dristhi and must not be used with the
cross-sectional BRFSS candidate.

## Intended prediction task

For adults without known diabetes at baseline, estimate the probability of a
**new clinically confirmed type 2 diabetes diagnosis within five years**.

This is a prospective prediction task. It is distinct from:

- self-reported diabetes status at a survey interview;
- laboratory-defined diabetes at a single examination; and
- a diagnosis or treatment recommendation.

## Required cohort contract

An approved source must supply, for each eligible participant:

1. A baseline date and evidence of no known diabetes before that date.
2. A clinically confirmed incident diabetes outcome and outcome date, or a
   documented five-year outcome-free follow-up period.
3. Baseline predictors measured before the outcome: age, recorded sex,
   BMI, blood-pressure history or measurement, smoking, activity, and—only
   where consistently captured—family history and prior gestational diabetes.
4. Participant-level dates or a documented time ordering that supports a
   five-year prediction horizon.
5. Data-use approval, a data dictionary, cohort flow, missing-data rules, and
   permissions consistent with this academic project.

The following are prohibited predictors: a prior diabetes diagnosis, diabetes
medication, a diabetes-status questionnaire response, a diagnostic lab result
that defines the outcome at baseline, a post-baseline measurement, and any
derived field that encodes the future outcome.

## Development plan

1. Freeze outcome, eligibility, predictors, preprocessing, primary metric,
   candidate algorithms, and threshold policy before training.
2. Use temporal splitting: earlier baseline dates for development and later
   dates for internal evaluation. Fit every imputer, scaler, feature transform,
   calibration method, and model choice only on development data.
3. Tune using validation data only. Reserve one untouched internal test set.
4. Evaluate the frozen model on a separate cohort or later time period never
   used for any modelling decision.
5. Report discrimination, calibration intercept/slope and curves, Brier score,
   confidence intervals, decision-curve analysis, and subgroup performance.
6. Decide whether a user-facing probability is acceptable only after calibration
   and independent human review. A score must remain labelled as a score until
   then.

## Release requirements

The UI may show a personal estimate only after all of these are completed:

- approved data access and provenance review;
- completed target-integrity and leakage audit;
- reproducible training code and artifact checksum;
- internal temporal and external evaluation;
- calibration and threshold-policy review;
- subgroup/fairness review and plain-language scope review;
- privacy/security review appropriate to the intended deployment;
- independent methodological and clinical review.

## Current access blocker

Framingham/BioLINCC is a possible longitudinal source, but its study group
requires full or expedited IRB/Ethics Committee approval for data release.
The freely available NHLBI teaching version must not be used for publication.
No request, account, or data-access action is performed by this project.

