# Dataset decision record — all-adult diabetes model

## Decision

The current NHANES candidate is not a suitable basis for a public future-risk
model. NHANES is cross-sectional, so it can support only a clearly labelled
current-status research task. It cannot establish later diabetes onset after a
baseline assessment.

## Ranked options

### 1. NIH All of Us Research Program — recommended for a release-minded research study

**Potential fit:** A large, longitudinal U.S. research resource with surveys,
physical measurements, and electronic health records. A predeclared study could
identify adults with no baseline diabetes evidence, use baseline common-person
predictors, and assess a documented incident diabetes outcome over a fixed
follow-up period.

**Why it is preferable:** It can support a more inclusive adult population and
an outcome recorded after baseline. It also permits planned temporal splits and
separate external/holdout evaluation designs.

**Access constraint:** The data are not a public download. A researcher must
register, verify identity, complete required responsible-conduct training,
accept the code of conduct, describe the project, and work within the Researcher
Workbench. This must be completed by the project owner/institution; it cannot
be bypassed by this repository.

**Before any analysis:** Obtain access, consult institutional ethics/IRB
requirements, define the phenotype and follow-up window with appropriate
clinical input, and create a data-use-compliant analysis plan.

### 2. Framingham Heart Study data through NHLBI BioLINCC — viable academic route, limited generalisability

**Potential fit:** Longitudinal clinical examinations and follow-up, including
men and women, with diabetes coding documentation.

**Strength:** Prospective follow-up can support an incident-outcome model if the
baseline diabetes exclusion, outcome coding, and predictor timing are confirmed
from the data dictionary.

**Limitations:** The source population is geographically and historically
narrow; it cannot alone justify a model for all common users. The full cohort
data request requires full or expedited ethics/IRB approval. The freely
available teaching dataset is explicitly unsuitable for publication.

### 3. NHANES — not a future-risk route

**Use only for:** Carefully gated research into cross-sectional, laboratory-
defined status, with no future-risk language and no public personal estimate.

**Reason not selected:** The cross-sectional design cannot show whether a person
developed diabetes after the baseline predictors were measured. The first
candidate also had poor positive predictive value and miscalibrated raw scores.

## Proposed study question after approved longitudinal access

Among adults with no documented diabetes at baseline, can a predeclared set of
non-laboratory, common-person inputs predict a documented incident type 2
diabetes outcome over a fixed follow-up window?

The study protocol must define:

1. baseline exclusion criteria and the exact outcome phenotype;
2. fixed prediction horizon and censoring rules;
3. inputs available before the outcome, with no diagnosis/treatment leakage;
4. development, calibration, untouched test, and external/temporal evaluation
   cohorts;
5. success criteria covering calibration, discrimination, precision/recall,
   subgroup performance, and net benefit;
6. a decision not to release if those criteria are not met.

## Sources checked

- NIH All of Us: Researcher Workbench access requirements and available data
  modalities.
- NHLBI BioLINCC: Framingham cohort access page and diabetes coding manual.
- CDC/NCHS: NHANES cross-sectional diabetes definitions and study design.

