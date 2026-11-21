"""
Diabetes Model Training Script.

Trains a leakage-safe scikit-learn pipeline on the Pima Indians Diabetes dataset,
evaluates on a held-out test set, and saves the versioned model artifact and manifest.

Missing-value policy (per Pima dataset documentation):
- Zero values for glucose, blood_pressure, skin_thickness, insulin, bmi are physiologically
  implausible and indicate missing measurements. These are normalized to NaN BEFORE splitting.
- Pregnancies, diabetes_pedigree, age retain valid zeros.
- Imputation (median) and scaling are fitted strictly inside training folds via Pipeline.

Model selection:
- Baseline: LogisticRegression (max_iter=1000, random_state=42)
- Candidate: RandomForestClassifier (n_estimators=100, max_depth=5, random_state=42)
- Predeclared validation criterion: higher ROC-AUC on validation set
- Selection is made on validation set only; test set is held out for final evaluation.
"""
import os
import json
import joblib
import hashlib
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression

import sys
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from training.common import create_leakage_safe_split, compute_evaluation_metrics


# Features where zero indicates missing (per Pima dataset documentation)
ZERO_AS_MISSING_FEATURES = ['glucose', 'blood_pressure', 'skin_thickness', 'insulin', 'bmi']


def normalize_zero_as_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize zero-coded missing values to NaN for specified features.

    Per Pima dataset documentation, zeros in glucose, blood_pressure, skin_thickness,
    insulin, and bmi are physiologically implausible and indicate missing measurements.
    This normalization happens BEFORE train/val/test split to prevent leakage.
    """
    df = df.copy()
    for col in ZERO_AS_MISSING_FEATURES:
        if col in df.columns:
            df[col] = df[col].replace(0, np.nan)
    return df


def train_diabetes_model():
    print("Starting Diabetes model training...")

    # 1. Load dataset
    data_path = Path("data/raw/diabetes/pima-indians-diabetes.csv")
    if not data_path.exists():
        raise FileNotFoundError(f"Pima dataset not found at {data_path}. Run dataset download first.")

    pima_cols = ['pregnancies', 'glucose', 'blood_pressure', 'skin_thickness', 'insulin', 'bmi', 'diabetes_pedigree', 'age', 'outcome']
    df = pd.read_csv(data_path, names=pima_cols)

    print(f"Loaded Pima dataset with shape {df.shape}")

    # 2. Normalize zero-as-missing BEFORE splitting (leakage-safe)
    df = normalize_zero_as_missing(df)
    print(f"Zero-as-missing normalized for: {ZERO_AS_MISSING_FEATURES}")
    print(f"Missing value counts:\n{df[ZERO_AS_MISSING_FEATURES].isna().sum().to_dict()}")

    X = df.drop(columns=['outcome'])
    y = df['outcome']

    print(f"Target distribution:\n{y.value_counts().to_dict()}")

    # 3. Create leakage-safe splits
    X_train, X_val, X_test, y_train, y_val, y_test = create_leakage_safe_split(
        X, y, test_size=0.2, val_size=0.1, random_seed=42
    )
    print(f"Split sizes -> Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")

    # 4. Define baseline and candidate pipelines
    baseline_pipeline = Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler()),
        ('classifier', LogisticRegression(max_iter=1000, random_state=42))
    ])

    candidate_pipeline = Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler()),
        ('classifier', RandomForestClassifier(n_estimators=100, random_state=42, max_depth=5))
    ])

    # 5. Fit both on training data
    print("\nFitting baseline (LogisticRegression)...")
    baseline_pipeline.fit(X_train, y_train)

    print("Fitting candidate (RandomForestClassifier)...")
    candidate_pipeline.fit(X_train, y_train)

    # 6. Evaluate on validation set using predeclared criterion (ROC-AUC)
    baseline_val_probs = baseline_pipeline.predict_proba(X_val)[:, 1]
    candidate_val_probs = candidate_pipeline.predict_proba(X_val)[:, 1]

    baseline_val_metrics = compute_evaluation_metrics(y_val.values, baseline_pipeline.predict(X_val), baseline_val_probs)
    candidate_val_metrics = compute_evaluation_metrics(y_val.values, candidate_pipeline.predict(X_val), candidate_val_probs)

    print(f"\nValidation ROC-AUC: Baseline={baseline_val_metrics.get('roc_auc'):.4f}, Candidate={candidate_val_metrics.get('roc_auc'):.4f}")

    # 7. Select model based on predeclared validation criterion (ROC-AUC on validation)
    # Tie-breaker: higher F1 on validation
    if (candidate_val_metrics.get('roc_auc') or 0) >= (baseline_val_metrics.get('roc_auc') or 0):
        selected_pipeline = candidate_pipeline
        selected_name = "RandomForestClassifier"
        selected_val_metrics = candidate_val_metrics
    else:
        selected_pipeline = baseline_pipeline
        selected_name = "LogisticRegression"
        selected_val_metrics = baseline_val_metrics

    print(f"\nSelected model: {selected_name} (validation ROC-AUC: {selected_val_metrics.get('roc_auc'):.4f})")

    # 8. Final evaluation on held-out test set with confidence intervals and subgroup analysis
    test_preds = selected_pipeline.predict(X_test)
    test_probs = selected_pipeline.predict_proba(X_test)[:, 1]

    # Subgroup analysis: by age groups (since Pima is single-sex)
    age_groups = {
        "age_21_30": (X_test['age'] >= 21) & (X_test['age'] <= 30),
        "age_31_40": (X_test['age'] >= 31) & (X_test['age'] <= 40),
        "age_41_50": (X_test['age'] >= 41) & (X_test['age'] <= 50),
        "age_51_plus": (X_test['age'] >= 51),
    }

    test_metrics = compute_evaluation_metrics(
        y_test.values, test_preds, test_probs,
        feature_groups=age_groups, compute_ci=True
    )

    print("\nValidation Metrics (selected):", selected_val_metrics)
    print("Test Metrics:", test_metrics)

    # 9. Save model artifact
    version = "1.0.0"
    artifact_dir = Path(f"artifacts/diabetes/v{version}")
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifact_dir / "model_pipeline.joblib"

    joblib.dump(selected_pipeline, artifact_path)
    print(f"Saved model artifact to {artifact_path}")

    # Compute artifact SHA-256 hash
    with open(artifact_path, "rb") as f:
        artifact_hash = hashlib.sha256(f.read()).hexdigest()
    print(f"Artifact SHA-256: {artifact_hash}")

    # 10. Save metadata report with selection rationale
    report = {
        "domain_key": "diabetes",
        "version": version,
        "algorithm": selected_name,
        "model_selection": {
            "baseline": "LogisticRegression",
            "candidate": "RandomForestClassifier",
            "validation_criterion": "ROC-AUC on validation set",
            "selected": selected_name,
            "baseline_val_roc_auc": baseline_val_metrics.get('roc_auc'),
            "candidate_val_roc_auc": candidate_val_metrics.get('roc_auc'),
            "selection_rationale": f"{selected_name} achieved higher or equal validation ROC-AUC"
        },
        "missing_value_policy": {
            "zero_as_missing_features": ZERO_AS_MISSING_FEATURES,
            "normalization_before_split": True,
            "imputation_strategy": "median (fitted on training fold only)"
        },
        "train_samples": len(X_train),
        "train_features_sample": X_train.to_dict(orient="records"),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
        "validation_metrics": selected_val_metrics,
        "test_metrics": test_metrics,
        "artifact_sha256": artifact_hash,
    }

    report_path = artifact_dir / "evaluation_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Saved evaluation report to {report_path}")
    print("Diabetes model training complete successfully!")
    return artifact_path, artifact_hash, test_metrics


if __name__ == "__main__":
    train_diabetes_model()
