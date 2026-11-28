"""Build the reproducible NHANES diabetes-model candidate offline.

This script implements the protocol in README.md. It deliberately fails on
missing input columns instead of silently changing the feature contract.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = PROJECT_ROOT / "data" / "nhanes_diabetes" / "raw"
ARTIFACT_DIR = PROJECT_ROOT / "artifacts" / "diabetes_nhanes" / "v0.2.0_candidate"
SEED = 42
FEATURES = [
    "age_years",
    "recorded_sex",
    "bmi",
    "waist_circumference_cm",
    "systolic_bp_mmhg",
    "diastolic_bp_mmhg",
    "current_smoker",
]


@dataclass(frozen=True)
class CohortFiles:
    directory: str
    filename_style: str


DEVELOPMENT = CohortFiles("development_2021_2023", "suffix_l")
EXTERNAL = CohortFiles("external_2017_2020", "prefix_p")


def _read(cohort: CohortFiles, stem: str) -> pd.DataFrame:
    filename = f"{stem}_L.XPT" if cohort.filename_style == "suffix_l" else f"P_{stem}.XPT"
    path = RAW_ROOT / cohort.directory / filename
    if not path.exists():
        raise FileNotFoundError(f"Required downloaded source file is missing: {path}")
    return pd.read_sas(path, format="xport", encoding="utf-8")


def _required(frame: pd.DataFrame, columns: set[str], source: str) -> None:
    missing = columns - set(frame.columns)
    if missing:
        raise ValueError(f"{source} is missing required columns: {sorted(missing)}")


def _mean_bp(frame: pd.DataFrame, prefix: str) -> pd.Series:
    columns = [f"{prefix}{index}" for index in (1, 2, 3)]
    _required(frame, {"SEQN", *columns}, "BPXO")
    return frame[columns].replace({7777.0: np.nan, 9999.0: np.nan}).mean(axis=1)


def build_cohort(cohort: CohortFiles) -> pd.DataFrame:
    """Return an analysis set with target built separately from every feature."""
    demo = _read(cohort, "DEMO")
    bmx = _read(cohort, "BMX")
    bpxo = _read(cohort, "BPXO")
    smq = _read(cohort, "SMQ")
    diq = _read(cohort, "DIQ")
    ghb = _read(cohort, "GHB")
    glu = _read(cohort, "GLU")

    _required(demo, {"SEQN", "RIDAGEYR", "RIAGENDR"}, "DEMO")
    _required(bmx, {"SEQN", "BMXBMI", "BMXWAIST"}, "BMX")
    _required(smq, {"SEQN", "SMQ020", "SMQ040"}, "SMQ")
    _required(diq, {"SEQN", "DIQ010"}, "DIQ")
    _required(ghb, {"SEQN", "LBXGH"}, "GHB")
    weight_column = "WTSAF2YR" if cohort.filename_style == "suffix_l" else "WTSAFPRP"
    _required(glu, {"SEQN", "LBXGLU", weight_column}, "GLU")

    bp = bpxo[["SEQN"]].copy()
    bp["systolic_bp_mmhg"] = _mean_bp(bpxo, "BPXOSY")
    bp["diastolic_bp_mmhg"] = _mean_bp(bpxo, "BPXODI")

    frame = demo[["SEQN", "RIDAGEYR", "RIAGENDR"]].merge(
        bmx[["SEQN", "BMXBMI", "BMXWAIST"]], on="SEQN", how="inner"
    ).merge(bp, on="SEQN", how="inner").merge(
        smq[["SEQN", "SMQ020", "SMQ040"]], on="SEQN", how="inner"
    ).merge(diq[["SEQN", "DIQ010"]], on="SEQN", how="inner").merge(
        ghb[["SEQN", "LBXGH"]], on="SEQN", how="inner"
    ).merge(glu[["SEQN", "LBXGLU", weight_column]], on="SEQN", how="inner")

    frame = frame.rename(
        columns={
            "RIDAGEYR": "age_years",
            "BMXBMI": "bmi",
            "BMXWAIST": "waist_circumference_cm",
        }
    )
    # NHANES RIAGENDR: 1 male, 2 female. Keep the app contract 0 female/1 male.
    frame["recorded_sex"] = frame["RIAGENDR"].map({1.0: 1, 2.0: 0})
    # NHANES SMQ040: 1 every day / 2 some days / 3 not at all.
    frame["current_smoker"] = frame["SMQ040"].map({1.0: 1, 2.0: 1, 3.0: 0})
    frame.loc[frame["SMQ020"] == 2.0, "current_smoker"] = 0

    # Restrict to eligible, previously undiagnosed adults. The diagnosis and lab
    # fields are used only to create/filter the label and are never model inputs.
    eligible = (frame["age_years"] >= 18) & (frame["DIQ010"] == 2.0)
    labs_present = frame["LBXGLU"].notna() & frame["LBXGH"].notna()
    # SAS transport zero can decode as a tiny positive float in pandas.
    # Valid NHANES fasting weights are far above 1; exclude encoded zero.
    fasting_eligible = frame[weight_column].notna() & (frame[weight_column] > 1.0)
    frame = frame.loc[eligible & labs_present & fasting_eligible].copy()
    frame["target"] = ((frame["LBXGLU"] >= 126.0) | (frame["LBXGH"] >= 6.5)).astype(int)
    frame = frame.dropna(subset=["recorded_sex", "current_smoker"])
    if frame["target"].nunique() != 2:
        raise ValueError("Cohort contract produced fewer than two target classes.")
    return frame[["SEQN", *FEATURES, "target"]].reset_index(drop=True)


def make_pipeline(kind: str) -> Pipeline:
    numeric = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    if kind == "logistic_c_0_1":
        estimator: Any = LogisticRegression(C=0.1, max_iter=2000, random_state=SEED)
    elif kind == "random_forest_depth_4":
        numeric = Pipeline([("imputer", SimpleImputer(strategy="median"))])
        estimator = RandomForestClassifier(
            n_estimators=400, max_depth=4, min_samples_leaf=5, random_state=SEED, n_jobs=-1
        )
    else:
        raise ValueError(f"Unknown predeclared candidate: {kind}")
    return Pipeline([("preprocess", ColumnTransformer([("features", numeric, FEATURES)], remainder="drop")), ("model", estimator)])


def metrics(y: pd.Series, scores: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    predicted = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, predicted, labels=[0, 1]).ravel()
    return {
        "sample_count": int(len(y)),
        "positive_count": int(y.sum()),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "accuracy": float(accuracy_score(y, predicted)),
        "precision": float(precision_score(y, predicted, zero_division=0)),
        "recall": float(recall_score(y, predicted, zero_division=0)),
        "specificity": float(tn / (tn + fp)) if tn + fp else None,
        "f1": float(f1_score(y, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, scores)),
        "brier_score": float(brier_score_loss(y, scores)),
        "threshold": threshold,
    }


def reliability_table(y: pd.Series, scores: np.ndarray) -> list[dict[str, float | int | None]]:
    """Report descriptive score calibration; this does not calibrate the model."""
    frame = pd.DataFrame({"target": y.to_numpy(), "score": scores})
    frame["bin"] = pd.cut(frame["score"], bins=np.linspace(0, 1, 11), include_lowest=True)
    rows: list[dict[str, float | int | None]] = []
    for interval, group in frame.groupby("bin", observed=False):
        rows.append(
            {
                "score_range": str(interval),
                "count": int(len(group)),
                "mean_score": float(group["score"].mean()) if len(group) else None,
                "observed_rate": float(group["target"].mean()) if len(group) else None,
            }
        )
    return rows


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    raise RuntimeError(
        "Candidate rebuild disabled: prior test cohorts have been inspected and the "
        "survey-design and missing-data audit is incomplete. Do not overwrite v0.2.0."
    )
    development = build_cohort(DEVELOPMENT)
    external = build_cohort(EXTERNAL)
    x = development[FEATURES]
    y = development["target"]
    x_train, x_holdout, y_train, y_holdout = train_test_split(x, y, test_size=0.30, stratify=y, random_state=SEED)
    x_validation, x_test, y_validation, y_test = train_test_split(
        x_holdout, y_holdout, test_size=2 / 3, stratify=y_holdout, random_state=SEED
    )

    candidate_results: dict[str, dict[str, Any]] = {}
    candidates = ("logistic_c_0_1", "random_forest_depth_4")
    for name in candidates:
        pipeline = make_pipeline(name)
        pipeline.fit(x_train, y_train)
        candidate_results[name] = metrics(y_validation, pipeline.predict_proba(x_validation)[:, 1])
    selected_name = max(candidates, key=lambda name: candidate_results[name]["roc_auc"])

    # Fit the frozen selected specification on train+validation only, leaving the
    # prespecified internal test and external cohort untouched until this point.
    final_pipeline = make_pipeline(selected_name)
    x_train_validation = pd.concat([x_train, x_validation], ignore_index=True)
    y_train_validation = pd.concat([y_train, y_validation], ignore_index=True)
    final_pipeline.fit(x_train_validation, y_train_validation)
    internal_scores = final_pipeline.predict_proba(x_test)[:, 1]
    external_scores = final_pipeline.predict_proba(external[FEATURES])[:, 1]
    internal_metrics = metrics(y_test, internal_scores)
    external_metrics = metrics(external["target"], external_scores)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    artifact_path = ARTIFACT_DIR / "model_pipeline.joblib"
    joblib.dump(final_pipeline, artifact_path)
    split_path = ARTIFACT_DIR / "split_definitions.json"
    # SEQN is a public-study record identifier; this local provenance file ties
    # the generated metrics to exact rows without copying raw NHANES data.
    split_path.write_text(
        json.dumps(
            {
                "seed": SEED,
                "development_cycle": "NHANES August 2021–August 2023",
                "train_seqn": development.loc[x_train.index, "SEQN"].astype(int).tolist(),
                "validation_seqn": development.loc[x_validation.index, "SEQN"].astype(int).tolist(),
                "test_seqn": development.loc[x_test.index, "SEQN"].astype(int).tolist(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    report = {
        "domain_key": "diabetes_nhanes_candidate",
        "version": "0.2.0-candidate",
        "publication_status": "gated_research_candidate",
        "target": "Concurrent laboratory-defined diabetes among adults without self-reported diabetes",
        "target_definition": "No self-reported diabetes (DIQ010=2), fasting plasma glucose >=126 mg/dL or HbA1c >=6.5%; negative when both are below thresholds.",
        "input_contract": FEATURES,
        "prohibited_input_categories": ["participant identifier", "diabetes diagnosis", "fasting glucose", "HbA1c", "medication", "derived label fields"],
        "development_data": "CDC/NCHS NHANES August 2021–August 2023",
        "external_data": "CDC/NCHS NHANES 2017–March 2020 pre-pandemic",
        "split_protocol": "Stratified 70/10/20 development split; preprocessing fitted only on training rows during selection.",
        "random_seed": SEED,
        "selection_criterion": "Validation ROC-AUC between two predeclared estimators only.",
        "threshold_policy": "Fixed 0.5 descriptive threshold; not approved for classification, screening, or clinical decisions.",
        "cohort_counts": {"development": int(len(development)), "external": int(len(external))},
        "candidate_validation_results": candidate_results,
        "selected_estimator": selected_name,
        "internal_test_results": internal_metrics,
        "external_evaluation_results": external_metrics,
        "internal_test_reliability_table": reliability_table(y_test, internal_scores),
        "external_reliability_table": reliability_table(external["target"], external_scores),
        "artifact_sha256": _sha256(artifact_path),
        "source_manifest_sha256": _sha256(RAW_ROOT / "SHA256SUMS.tsv"),
        "split_definitions_sha256": _sha256(split_path),
        "software": {"scikit_learn": "1.9.1", "pandas": "3.0.6", "python": "3.14"},
        "train_features_sample": x_train.sample(n=min(200, len(x_train)), random_state=SEED).to_dict(orient="records"),
    }
    report_path = ARTIFACT_DIR / "evaluation_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"artifact": str(artifact_path), "selected": selected_name, "internal": internal_metrics, "external": external_metrics}, indent=2))


if __name__ == "__main__":
    main()
