"""Train a new lifestyle candidate and evaluate on a fresh NHANES cycle.

Development data: only the original 70% training and 10% validation portions
of NHANES 2021-2023. The previously used 20% test portion is excluded.
External evaluation data: NHANES 2013-2014, held out from model selection.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
FEATURES = [
    "age",
    "sex",
    "moderate_activity_minutes_week",
    "vigorous_activity_minutes_week",
    "sedentary_minutes_day",
    "current_smoker",
]
SEED = 42


def _read_xpt(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Required local NHANES file is missing: {path}")
    return pd.read_sas(path, format="xport", encoding="infer")


def _source_hashes(folder: Path, names: list[str]) -> dict[str, str]:
    return {
        name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
        for name in names
    }


def _activity_minutes(
    frame: pd.DataFrame, yes_col: str, days_col: str, duration_col: str
) -> pd.Series:
    yes = pd.to_numeric(frame[yes_col], errors="coerce")
    days = pd.to_numeric(frame[days_col], errors="coerce")
    duration = pd.to_numeric(frame[duration_col], errors="coerce")
    valid = days.between(1, 7) & duration.between(10, 1439)
    weekly = (days * duration).where(valid)
    weekly.loc[yes == 2] = 0.0
    return weekly.where(yes.isin([1, 2]))


def _smoking_status(frame: pd.DataFrame) -> pd.Series:
    ever = pd.to_numeric(frame["SMQ020"], errors="coerce").replace({7: np.nan, 9: np.nan})
    now = pd.to_numeric(frame["SMQ040"], errors="coerce").replace({7: np.nan, 9: np.nan})
    status = pd.Series(np.nan, index=frame.index, dtype=float)
    status.loc[ever == 2] = 0.0
    status.loc[(ever == 1) & (now == 3)] = 0.0
    status.loc[(ever == 1) & now.isin([1, 2])] = 1.0
    return status


def load_external_cycle(folder: Path) -> pd.DataFrame:
    """Load NHANES 2013-2014 and harmonize its weekday sleep and activity fields."""
    prefix, suffix = "", "_H"
    demo = _read_xpt(folder / f"{prefix}DEMO{suffix}.XPT")
    sleep = _read_xpt(folder / f"{prefix}SLQ{suffix}.XPT")
    activity = _read_xpt(folder / f"{prefix}PAQ{suffix}.XPT")
    smoking = _read_xpt(folder / f"{prefix}SMQ{suffix}.XPT")
    frame = demo.merge(sleep, on="SEQN", how="left")
    frame = frame.merge(activity, on="SEQN", how="left")
    frame = frame.merge(smoking, on="SEQN", how="left")

    age = pd.to_numeric(frame["RIDAGEYR"], errors="coerce")
    sleep_hours = pd.to_numeric(frame["SLD010H"], errors="coerce")
    eligible = (age >= 18) & sleep_hours.notna() & (sleep_hours < 70)
    frame = frame.loc[eligible].copy()
    sleep_hours = sleep_hours.loc[eligible]

    result = pd.DataFrame(index=frame.index)
    result["age"] = pd.to_numeric(frame["RIDAGEYR"], errors="coerce")
    result["sex"] = pd.to_numeric(frame["RIAGENDR"], errors="coerce").map({2: 0, 1: 1})
    result["moderate_activity_minutes_week"] = _activity_minutes(
        frame, "PAQ665", "PAQ670", "PAD675"
    )
    result["vigorous_activity_minutes_week"] = _activity_minutes(
        frame, "PAQ650", "PAQ655", "PAD660"
    )
    sedentary = pd.to_numeric(frame["PAD680"], errors="coerce")
    result["sedentary_minutes_day"] = sedentary.where(sedentary.between(0, 1439))
    result["current_smoker"] = _smoking_status(frame)
    result["target"] = (sleep_hours < 7).astype(int)
    result["cycle"] = "2013-2014"
    return result.reset_index(drop=True)


def load_current_cycle() -> pd.DataFrame:
    from src.healthintel.domain.lifestyle_parser import parse_nhanes_lifestyle_data

    frame = parse_nhanes_lifestyle_data(PROJECT_ROOT / "data/raw/lifestyle")
    result = frame[FEATURES + ["target"]].copy()
    result["cycle"] = "2021-2023"
    return result


def make_pipeline(classifier) -> Pipeline:
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("classifier", classifier),
    ])


def candidates() -> dict[str, object]:
    return {
        "logistic_balanced": LogisticRegression(
            max_iter=2000, class_weight="balanced", random_state=SEED
        ),
        "random_forest_balanced": RandomForestClassifier(
            n_estimators=300, max_depth=5, min_samples_leaf=10,
            class_weight="balanced_subsample", random_state=SEED, n_jobs=-1,
        ),
        "gradient_boosting": GradientBoostingClassifier(
            n_estimators=150, learning_rate=0.05, max_depth=2,
            min_samples_leaf=10, random_state=SEED,
        ),
    }


def _threshold_by_f1(y_true: np.ndarray, scores: np.ndarray) -> float:
    thresholds = np.unique(np.concatenate([np.linspace(0.05, 0.95, 91), scores]))
    return float(max(
        thresholds,
        key=lambda value: (f1_score(y_true, scores >= value, zero_division=0), value),
    ))


def _metrics(y_true: np.ndarray, scores: np.ndarray, threshold: float) -> dict:
    from training.common import compute_evaluation_metrics

    predictions = (scores >= threshold).astype(int)
    return compute_evaluation_metrics(
        y_true, predictions, scores, compute_ci=True
    )


def main() -> None:
    test_dir = PROJECT_ROOT / "data/raw/lifestyle_external_2013_2014"
    current_dir = PROJECT_ROOT / "data/raw/lifestyle"
    current = load_current_cycle()
    from training.common import create_leakage_safe_split

    X_train, X_val, X_previous_test, y_train, y_val, _ = create_leakage_safe_split(
        current[FEATURES], current["target"].astype(int),
        test_size=0.20, val_size=0.10, random_seed=SEED,
    )
    # The previous test partition is intentionally held aside and never read
    # for model selection, threshold selection, fitting, or reporting here.
    X_dev = pd.concat([X_train, X_val])
    y_dev = pd.concat([y_train, y_val]).astype(int).to_numpy()
    external = load_external_cycle(test_dir)
    X_external = external[FEATURES]
    y_external = external["target"].astype(int).to_numpy()

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    candidate_scores = {}
    fitted_candidates = {}
    for name, classifier in candidates().items():
        pipeline = make_pipeline(classifier)
        oof = cross_val_predict(
            pipeline, X_train, y_train.astype(int), cv=cv,
            method="predict_proba", n_jobs=1
        )[:, 1]
        candidate_scores[name] = {
            "roc_auc_oof": float(roc_auc_score(y_train, oof)),
            "f1_at_0_5_oof": float(f1_score(y_train, oof >= 0.5, zero_division=0)),
        }
        fitted_candidates[name] = (pipeline, oof)

    selected_name = max(candidate_scores, key=lambda name: candidate_scores[name]["roc_auc_oof"])
    selected_pipeline, oof_scores = fitted_candidates[selected_name]
    threshold = _threshold_by_f1(y_train.to_numpy(), oof_scores)
    selected_pipeline.fit(X_dev, y_dev)
    external_scores = selected_pipeline.predict_proba(X_external)[:, 1]
    external_metrics = _metrics(y_external, external_scores, threshold)

    version = "1.1.0"
    output_dir = PROJECT_ROOT / "artifacts/lifestyle" / f"v{version}"
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = output_dir / "model_pipeline.joblib"
    joblib.dump(selected_pipeline, artifact_path)
    artifact_hash = hashlib.sha256(artifact_path.read_bytes()).hexdigest()

    files_2021 = ["DEMO_L.XPT", "SLQ_L.XPT", "PAQ_L.XPT", "SMQ_L.XPT"]
    files_2013 = ["DEMO_H.XPT", "SLQ_H.XPT", "PAQ_H.XPT", "SMQ_H.XPT"]
    report = {
        "domain_key": "lifestyle",
        "version": version,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "target": "NHANES self-reported usual weekday/workday sleep under 7 hours",
        "features": FEATURES,
        "training_cycles": {"2021-2023": int(len(y_dev))},
        "training_sample_count": int(len(y_dev)),
        "training_class_counts": {
            "0": int((y_dev == 0).sum()), "1": int((y_dev == 1).sum())
        },
        "selection": {
            "method": "5-fold stratified out-of-fold ROC-AUC on the original 70% training partition",
            "threshold_method": "F1-optimal threshold selected from out-of-fold training scores",
            "random_seed": SEED,
            "split_sizes": {
                "training_for_cv": int(len(X_train)),
                "validation_added_to_final_fit": int(len(X_val)),
                "previous_test_excluded": int(len(X_previous_test)),
            },
            "candidate_scores": candidate_scores,
            "selected_candidate": selected_name,
            "threshold": threshold,
        },
        "external_evaluation": {
            "cycle": "2013-2014",
            "sample_count": int(len(y_external)),
            "class_counts": {"0": int((y_external == 0).sum()), "1": int((y_external == 1).sum())},
            "metrics": external_metrics,
            "weighting_note": "Raw unweighted sample metrics; not population estimates.",
        },
        "data_sha256": {
            "2013-2014": _source_hashes(test_dir, files_2013),
            "2021-2023": _source_hashes(current_dir, files_2021),
        },
        "artifact_sha256": artifact_hash,
        "probability_calibrated": False,
        "test_set_note": "The previously used 2021-2023 test split was excluded from selection and fitting. The 2013-2014 cycle was reserved as an independent external evaluation for this model version.",
    }
    report_path = output_dir / "evaluation_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "artifact": str(artifact_path),
        "artifact_sha256": artifact_hash,
        "selected": selected_name,
        "threshold": threshold,
        "external_sample_count": len(y_external),
        "external_metrics": external_metrics,
        "report": str(report_path),
    }, indent=2))


if __name__ == "__main__":
    main()
