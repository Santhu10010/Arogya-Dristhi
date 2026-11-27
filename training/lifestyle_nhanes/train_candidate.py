"""Train a research-only, ten-feature NHANES self-rated-health candidate."""
from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path
from urllib.request import urlopen

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, average_precision_score, brier_score_loss, confusion_matrix,
    f1_score, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "lifestyle_nhanes"
OUTPUT = ROOT / "artifacts" / "lifestyle" / "v3.0.0_candidate"
SEED = 42
FEATURES = [
    "age", "sex", "bmi", "sleep_hours_weekday", "moderate_min_week",
    "vigorous_min_week", "sedentary_min_day", "current_smoker",
    "alcohol_drinks_week", "hours_worked_week",
]


def read_component(year, stem, columns):
    newer = year == 2021
    name = f"{stem}_L.XPT" if newer else f"P_{stem}.XPT"
    url = f"https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{year}/DataFiles/{name}"
    existing_dir = "development_2021_2023" if newer else "external_2017_2020"
    cached = ROOT / "data" / "nhanes_diabetes" / "raw" / existing_dir / name
    path = cached if cached.exists() else RAW / str(year) / name
    if not path.exists():
        print(f"Downloading {name}", flush=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=60) as response:
            contents = response.read()
        if not contents.startswith(b"HEADER RECORD"):
            raise ValueError(f"Unexpected XPT content for {name}")
        path.write_bytes(contents)
    data = pd.read_sas(path, format="xport", encoding="utf-8")
    missing = {"SEQN", *columns} - set(data.columns)
    if missing or data.SEQN.duplicated().any():
        raise ValueError(f"Invalid source schema for {name}: missing {missing} or duplicate IDs")
    return data[["SEQN", *columns]], {
        "url": url, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": len(data),
    }


def valid(series, minimum, maximum):
    return series.where(series.between(minimum, maximum))


def zero(series):
    # XPORT numeric zero can decode to the smallest positive float.
    return series.abs() < 1e-10


def newer_activity(data, quantity, unit, duration):
    frequency = data[quantity]
    unit_multiplier = data[unit].astype(str).str.strip().map(
        {"D": 7, "W": 1, "M": 12 / 52, "Y": 1 / 52}
    )
    weekly = valid(frequency, 0, 365) * unit_multiplier * valid(data[duration], 1, 1439)
    return valid(weekly.mask(zero(frequency), 0).round(), 0, 2000)


def older_activity(data, flag, days, duration):
    weekly = valid(data[days], 1, 7) * valid(data[duration], 10, 1439)
    weekly = weekly.where(data[flag] == 1).mask(data[flag] == 2, 0)
    return valid(weekly, 0, 2000)


def cohort(year):
    newer = year == 2021
    weight = "WTMEC2YR" if newer else "WTMECPRP"
    activity_columns = (
        ["PAD790Q", "PAD790U", "PAD800", "PAD810Q", "PAD810U", "PAD820", "PAD680"]
        if newer else ["PAQ650", "PAQ655", "PAD660", "PAQ665", "PAQ670", "PAD675", "PAD680"]
    )
    components = {
        "DEMO": ["RIDAGEYR", "RIAGENDR", weight],
        "BMX": ["BMXBMI"],
        "SLQ": ["SLD012"],
        "PAQ": activity_columns,
        "SMQ": ["SMQ020", "SMQ040"],
        "ALQ": ["ALQ111", "ALQ121", "ALQ130"],
        "OCQ": ["OCD150", "OCQ180"],
        "HUQ": ["HUQ010"],
    }
    data = None
    sources = {}
    for name, columns in components.items():
        part, sources[name] = read_component(year, name, columns)
        data = part if data is None else data.merge(part, on="SEQN", how="left", validate="one_to_one")
    counts = {"demographics": len(data)}
    data = data.loc[data.RIDAGEYR.ge(18)].copy()
    counts["adults"] = len(data)
    data = data.loc[data[weight].gt(1)].copy()
    counts["exam_sample"] = len(data)
    data = data.loc[data.HUQ010.isin([1, 2, 3, 4, 5]) & data.RIAGENDR.isin([1, 2])].copy()

    result = pd.DataFrame(index=data.index)
    result["SEQN"] = data.SEQN.astype(int)
    result["age"] = valid(data.RIDAGEYR, 18, 80)
    result["sex"] = data.RIAGENDR.map({1: 1, 2: 0})
    result["bmi"] = valid(data.BMXBMI, 12, 80)
    result["sleep_hours_weekday"] = valid(data.SLD012, 2, 14)
    if newer:
        result["moderate_min_week"] = newer_activity(data, "PAD790Q", "PAD790U", "PAD800")
        result["vigorous_min_week"] = newer_activity(data, "PAD810Q", "PAD810U", "PAD820")
    else:
        result["moderate_min_week"] = older_activity(data, "PAQ665", "PAQ670", "PAD675")
        result["vigorous_min_week"] = older_activity(data, "PAQ650", "PAQ655", "PAD660")
    result["sedentary_min_day"] = valid(data.PAD680, 0, 1440).round()
    smoker = data.SMQ040.map({1: 1, 2: 1, 3: 0}).where(data.SMQ020 == 1)
    result["current_smoker"] = smoker.mask(data.SMQ020 == 2, 0)
    frequency = data.ALQ121.map({
        1: 7, 2: 5.5, 3: 3.5, 4: 2, 5: 1,
        6: 30 / 52, 7: 12 / 52, 8: 9 / 52, 9: 4.5 / 52, 10: 1.5 / 52,
    })
    weekly_drinks = frequency * valid(data.ALQ130, 1, 15)
    weekly_drinks = weekly_drinks.mask(data.ALQ111.eq(2) | zero(data.ALQ121), 0)
    result["alcohol_drinks_week"] = valid(weekly_drinks, 0, 50)
    hours = valid(data.OCQ180, 5, 80).where(data.OCD150 == 1)
    result["hours_worked_week"] = hours.mask(data.OCD150.isin([2, 3, 4]), 0)
    result["target"] = data.HUQ010.isin([4, 5]).astype(int)
    if result.age.isna().any() or result.target.nunique() != 2:
        raise ValueError("Unexpected age or target contract")
    counts["eligible"] = len(result)
    counts["positive"] = int(result.target.sum())
    counts["missing"] = result[FEATURES].isna().sum().astype(int).to_dict()
    print(year, counts, flush=True)
    return result.reset_index(drop=True), sources, counts


def metrics(y, score):
    prediction = score >= 0.5
    tn, fp, fn, tp = confusion_matrix(y, prediction, labels=[0, 1]).ravel()
    bins = np.minimum((score * 10).astype(int), 9)
    reliability = []
    for index in range(10):
        mask = bins == index
        if mask.any():
            reliability.append({
                "lower": index / 10, "upper": (index + 1) / 10,
                "count": int(mask.sum()), "mean_score": float(score[mask].mean()),
                "observed_rate": float(y.to_numpy()[mask].mean()),
            })
    return {
        "n": len(y), "positive": int(y.sum()),
        "roc_auc": float(roc_auc_score(y, score)),
        "average_precision": float(average_precision_score(y, score)),
        "accuracy": float(accuracy_score(y, prediction)),
        "precision": float(precision_score(y, prediction, zero_division=0)),
        "recall": float(recall_score(y, prediction, zero_division=0)),
        "specificity": float(tn / (tn + fp)),
        "f1": float(f1_score(y, prediction, zero_division=0)),
        "brier_score": float(brier_score_loss(y, score)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "reliability_bins": reliability,
    }


def models():
    return {
        "logistic": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(C=0.1, max_iter=1000, random_state=SEED)),
        ]),
        "gradient_boosting": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", HistGradientBoostingClassifier(
                max_iter=120, max_leaf_nodes=15, min_samples_leaf=40,
                l2_regularization=1, random_state=SEED)),
        ]),
    }


def lime_background(fit_data):
    """Use only inputs from the final fitting partition, without IDs or labels."""
    rows = fit_data[FEATURES].sample(n=200, random_state=SEED)
    return rows.astype(object).where(rows.notna(), None).to_dict(orient="records")


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"Preserving existing candidate at {OUTPUT}")
    development, dev_sources, dev_counts = cohort(2021)
    train, remainder = train_test_split(
        development, test_size=0.30, stratify=development.target, random_state=SEED)
    validation, test = train_test_split(
        remainder, test_size=0.5, stratify=remainder.target, random_state=SEED)
    candidates = models()
    comparison = {}
    for name, model in candidates.items():
        model.fit(train[FEATURES], train.target)
        comparison[name] = metrics(validation.target, model.predict_proba(validation[FEATURES])[:, 1])
        print(name, comparison[name]["roc_auc"], flush=True)
    selected = max(comparison, key=lambda name: comparison[name]["roc_auc"])
    final_data = pd.concat([train, validation], ignore_index=True)
    model = candidates[selected]
    model.fit(final_data[FEATURES], final_data.target)
    internal = metrics(test.target, model.predict_proba(test[FEATURES])[:, 1])
    external, ext_sources, ext_counts = cohort(2017)
    historical = metrics(external.target, model.predict_proba(external[FEATURES])[:, 1])
    complete = external.dropna(subset=FEATURES)
    complete_case = metrics(complete.target, model.predict_proba(complete[FEATURES])[:, 1])

    OUTPUT.mkdir(parents=True)
    artifact = OUTPUT / "model_pipeline.joblib"
    joblib.dump(model, artifact)
    split_file = OUTPUT / "split_definitions.json"
    split_file.write_text(json.dumps({
        "seed": SEED, "train": train.SEQN.tolist(),
        "validation": validation.SEQN.tolist(), "test": test.SEQN.tolist(),
    }, indent=2), encoding="utf-8")
    report = {
        "status": "exploratory_offline_candidate",
        "target": "HUQ010 fair/poor versus excellent/very good/good self-rated health",
        "features": FEATURES, "seed": SEED, "threshold": 0.5,
        "development_cycle": "2021–2023", "historical_cycle": "2017–March 2020",
        "source_files": {"development": dev_sources, "historical": ext_sources},
        "cohort_flow": {"development": dev_counts, "historical": ext_counts},
        "split_counts": {"train": len(train), "validation": len(validation), "test": len(test)},
        "selected": selected, "validation": comparison, "internal_test": internal,
        "historical_evaluation": historical, "historical_complete_case": complete_case,
        "train_features_sample": lime_background(final_data),
        "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
        "split_sha256": hashlib.sha256(split_file.read_bytes()).hexdigest(),
        "versions": {"python": platform.python_version(), "sklearn": sklearn.__version__,
                     "pandas": pd.__version__, "numpy": np.__version__, "joblib": joblib.__version__},
        "limitations": [
            "Unweighted sample metrics without survey-design uncertainty.",
            "Historical physical-activity questionnaire differs by cycle.",
            "Work hours may reflect current health and employment circumstances.",
            "Self-rated health is contemporaneous and subjective; no clinical or future-risk claim.",
            "Uncalibrated score; no independently reproduced calibration or release review.",
        ],
    }
    (OUTPUT / "evaluation_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("selected", "internal_test", "historical_evaluation")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
