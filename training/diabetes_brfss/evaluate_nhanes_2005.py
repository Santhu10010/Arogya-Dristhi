"""Evaluate the frozen BRFSS model on a separately collected NHANES cohort."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from urllib.request import urlopen

import pandas as pd
import sklearn

from training.diabetes_brfss.older_years import FEATURES, ROOT
from training.evaluate_frozen_models import DIABETES, DIABETES_SHA256, REPORTS, frozen_pipeline, measure

CDC = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2005/DataFiles"
CACHE = ROOT / "data" / "diabetes_external_nhanes_2005"
COMPONENTS = {
    "DEMO_D": ["RIDAGEYR", "RIAGENDR"],
    "DIQ_D": ["DIQ010"],
    "BMX_D": ["BMXBMI"],
    "SMQ_D": ["SMQ020", "SMQ040"],
    "PAQ_D": ["PAD200", "PAD320"],
    "HSQ_D": ["HSD010", "HSQ470", "HSQ480"],
}


def load_component(item):
    stem, columns = item
    filename = f"{stem}.XPT"
    url = f"{CDC}/{filename}"
    path = CACHE / filename
    if path.exists():
        contents = path.read_bytes()
    else:
        with urlopen(url, timeout=45) as response:
            contents = response.read()
    if not contents.startswith(b"HEADER RECORD"):
        raise ValueError(f"Unexpected file format: {url}")
    data = pd.read_sas(BytesIO(contents), format="xport")[["SEQN", *columns]]
    if data.SEQN.isna().any() or data.SEQN.duplicated().any():
        raise ValueError(f"Invalid respondent IDs in {stem}")
    if not path.exists():
        path.write_bytes(contents)
    source = {"url": url, "codebook": f"{CDC}/{stem}.htm", "sha256": hashlib.sha256(contents).hexdigest()}
    return data, source


def harmonize(data):
    # Adult smoking items and the pregnancy exclusion in DIQ010 both apply from age 20.
    adults = data.loc[data.RIDAGEYR.ge(20) & data.RIAGENDR.isin([1, 2])]
    cohort = adults.loc[adults.DIQ010.isin([1, 2])]
    x = pd.DataFrame(index=cohort.index)
    x["age_group"] = ((cohort.RIDAGEYR - 25) // 5 + 2).clip(1, 13)
    x["recorded_sex"] = cohort.RIAGENDR.map({1: 1, 2: 0})
    x["bmi"] = cohort.BMXBMI.where(cohort.BMXBMI.between(12, 80))
    x["current_smoker"] = cohort.SMQ040.map({1: 1, 2: 1, 3: 0}).where(cohort.SMQ020.eq(1))
    x.loc[cohort.SMQ020.eq(2), "current_smoker"] = 0
    yes = cohort.PAD200.eq(1) | cohort.PAD320.eq(1)
    no = cohort.PAD200.eq(2) & cohort.PAD320.eq(2)
    x["leisure_time_activity"] = pd.Series(float("nan"), index=x.index).mask(yes, 1).mask(no, 0)
    x["general_health"] = cohort.HSD010.where(cohort.HSD010.between(1, 5))
    x["physical_unhealthy_days"] = cohort.HSQ470.where(cohort.HSQ470.between(0, 30))
    x["mental_unhealthy_days"] = cohort.HSQ480.where(cohort.HSQ480.between(0, 30))
    return x[FEATURES], cohort.DIQ010.eq(1), len(adults)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        loaded = list(pool.map(load_component, COMPONENTS.items()))
    data = loaded[0][0]
    for other, _ in loaded[1:]:
        data = data.merge(other, on="SEQN", how="left", validate="one_to_one")
    x, y, adult_count = harmonize(data)
    model = frozen_pipeline(DIABETES, DIABETES_SHA256)
    if list(model.feature_names_in_) != FEATURES:
        raise ValueError("Frozen pipeline feature schema mismatch")
    complete = x.notna().all(axis=1)
    report = {
        "artifact_sha256": DIABETES_SHA256,
        "scikit_learn_version": sklearn.__version__,
        "dataset": "CDC/NCHS NHANES 2005–2006, independently collected from BRFSS",
        "source_files": {stem: entry[1] for stem, entry in zip(COMPONENTS, loaded)},
        "demographics_rows": len(data),
        "eligible_age_and_sex_rows": adult_count,
        "missing_predictors": {name: int(x[name].isna().sum()) for name in FEATURES},
        "protocol": (
            "Adults aged 20+ with recorded sex and valid non-borderline DIQ010 (yes vs no). "
            "Fixed trained pipeline, including original missing-value handling, at the unchanged "
            "0.5 cutoff. Complete-case sensitivity analysis; no refitting or threshold selection."
        ),
        "limitations": [
            "Historical cross-survey comparison, not independent reproduction by a separate reviewer.",
            "Measured BMI versus self-reported height/weight-derived BMI in BRFSS.",
            "NHANES leisure activity uses moderate/vigorous bouts of at least 10 minutes; "
            "BRFSS uses a broader leisure-time activity item.",
            "Unweighted descriptive results; NHANES sampling and interview modes differ from BRFSS.",
            "Self-reported prior diagnosis, not undiagnosed or future disease, not clinical validation.",
        ],
        "test": measure(y, model.predict_proba(x)[:, 1]),
        "complete_case_sensitivity": measure(y.loc[complete], model.predict_proba(x.loc[complete])[:, 1]),
    }
    REPORTS.mkdir(parents=True, exist_ok=True)
    dest = REPORTS / "diabetes_v0.3.0_external_nhanes_2005_2006.json"
    dest.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for key in ("test", "complete_case_sensitivity"):
        m = report[key]
        print(f"{key}: n={m['sample_count']}, ROC-AUC={m['roc_auc']:.6f}, recall={m['recall']:.6f}")


if __name__ == "__main__":
    main()
