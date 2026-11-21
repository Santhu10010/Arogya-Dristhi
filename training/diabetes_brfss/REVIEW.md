# BRFSS all-adult diabetes-status candidate — initial evidence review

## Result

**Decision: do not replace the public Pima academic-demo module yet.** The
candidate is a reproducible offline artifact, not a released model.

## Frozen run

- Development: CDC BRFSS 2023 annual public-use file; 418,492 eligible rows.
- Time-separated evaluation: CDC BRFSS 2024 annual public-use file.
- Eligible 2023 statuses: 59,786 positive / 358,706 negative.
- Selected on the predeclared 2023 validation ROC-AUC criterion:
  `random_forest_depth_4`.
- Artifact SHA-256:
  `60df82b392178e9c1d886caa5a778b9621a3d6aac96238c7e79a2bbaf01ec6bb`.

## Results

| Evaluation | ROC-AUC | Precision at fixed 0.50 | Recall at fixed 0.50 |
| --- | ---: | ---: | ---: |
| 2023 held-out test | 0.7520 | 0.2438 | 0.7790 |
| 2024 time-separated evaluation | 0.7496 | 0.2541 | 0.7633 |

The discrimination is broadly stable across the two annual files. It is not
strong enough to justify personal-health messaging on its own, and the raw
model score has not been approved as a probability.

## Key limitation found

At the frozen 0.50 descriptive threshold, the 2024 age 65+ subgroup had
specificity 0.2801: many people without a recorded diabetes diagnosis would
be flagged. The age 18–44 subgroup had no positive classifications at that
same threshold. Those differences make a single public-facing cutoff
inappropriate without a predeclared threshold-policy and equity review.

## What this candidate can and cannot say

It models associations with **self-reported clinician-diagnosed diabetes
status at a U.S. BRFSS interview**. It cannot diagnose diabetes, estimate a
person's probability, or predict future onset. It is not a substitute for a
clinical test.

## Remaining release blockers

1. Full-sample confidence intervals and a documented uncertainty plan.
2. Calibration and threshold-policy review without using the 2023 test or 2024
   dataset for tuning.
3. Human review of source provenance, plain-language wording, and subgroup
   limitations.
4. An explicit approved migration plan that retires the Pima-specific artifact,
   UI copy, model card, and tests as one coherent release.

Until all four are complete, `artifacts/diabetes_brfss/v0.1.0_candidate` must
remain disconnected from the application.
