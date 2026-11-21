# BRFSS v0.2 all-adult candidate — final external evidence review

## Frozen model and evaluation

- Model: regularised logistic regression (`C=0.1`).
- Development and tuning: only the original 2023 BRFSS 70% training and 10%
  validation rows. The original 2023 held-out test and every 2024 record were
  excluded from v0.2 model selection.
- Final external evaluation: untouched CDC BRFSS 2025 annual public-use file,
  342,539 eligible respondents.
- Artifact SHA-256:
  `b5135fa4f2dfbd8f17dde55779995415b12b5168ad62adc3bf450beb449b4071`.

## External result

| Measure | 2025 result |
| --- | ---: |
| ROC-AUC (95% CI) | 0.7850 (0.7830–0.7869) |
| Brier score (95% CI) | 0.1120 (0.1113–0.1128) |
| Precision at frozen 0.50 threshold | 0.4865 |
| Recall at frozen 0.50 threshold | 0.1005 |
| Specificity at frozen 0.50 threshold | 0.9811 |

## Subgroup signal

The threshold has low recall in every reported age band: 0.03 for ages 18–44,
0.07 for ages 45–64, and 0.13 for ages 65+. ROC-AUC is also lower in the 65+
group (0.70) than in the 18–44 group (0.80). Reported-sex ROC-AUC values are
0.78 for female and 0.79 for male source categories.

## Decision

**Do not replace the public Pima academic demo or show this model to common
people as a personal assessment.** The candidate has reasonable cohort-level
discrimination, but its endpoint is reported existing diabetes status, not
future risk or diagnosis. The frozen 0.50 descriptive threshold has inadequate
recall for any personal-health use, and raw scores are not approved as personal
probabilities.

The artifact may be retained as a reproducible classroom example of model
development, external evaluation, confidence intervals, subgroup analysis, and
the difference between discrimination and useful decision performance.
