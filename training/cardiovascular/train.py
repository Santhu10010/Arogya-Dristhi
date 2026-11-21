"""
Cardiovascular Model Training Script.

Trains a leakage-safe scikit-learn pipeline on the UCI Cleveland Heart Disease dataset,
evaluates on a held-out test set, and saves the versioned model artifact and manifest.

Missing-value policy:
- Missing values marked as '?' in ca and thal are read as NaN by pd.read_csv(na_values='?')
- Imputation (median) and scaling are fitted strictly inside training folds via Pipeline.

Model selection:
- Baseline: LogisticRegression (max_iter=1000, random_state=42)
- Candidate: RandomForestClassifier (n_estimators=100, max_depth=5, random_state=42)
- Predeclared validation criterion: higher ROC-AUC on validation set
- Selection is made on validation set only; test set is held out for final evaluation.

Note on ca feature: Local Cleveland file contains ca values 0-3 only. Schema maximum remains 3.
If future data sources contain ca=4, schema and manifest must be updated with documentation.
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


def train_cardiovascular_model():
    print("Starting Cardiovascular model training...")

    # 1. Load dataset
    data_path = Path("data/raw/cardiovascular/processed.cleveland.data")
    if not data_path.exists():
        raise FileNotFoundError(f"Cleveland dataset not found at {data_path}. Run dataset download first.")

    col_names = ['age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 'restecg', 'thalach', 'exang', 'oldpeak', 'slope', 'ca', 'thal', 'num']
    df = pd.read_csv(data_path, names=col_names, na_values='?')

    print(f"Loaded dataset with shape {df.shape}")
    print(f"Missing values before split:\n{df.isna().sum().to_dict()}")

    # Clean target: original num is 0 (no disease) and 1,2,3,4 (disease). Convert to binary: 0 vs >=1
    df['target'] = (df['num'] > 0).astype(int)
    X = df.drop(columns=['num', 'target'])
    y = df['target']

    print(f"Target distribution:\n{y.value_counts().to_dict()}")

    # 2. Create leakage-safe splits
    X_train, X_val, X_test, y_train, y_val, y_test = create_leakage_safe_split(
        X, y, test_size=0.2, val_size=0.1, random_seed=42
    )
    print(f"Split sizes -> Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")

    # 3. Define baseline and candidate pipelines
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

    # 4. Fit both on training data
    print("\nFitting baseline (LogisticRegression)...")
    baseline_pipeline.fit(X_train, y_train)

    print("Fitting candidate (RandomForestClassifier)...")
    candidate_pipeline.fit(X_train, y_train)

    # 5. Evaluate on validation set using predeclared criterion (ROC-AUC)
    baseline_val_probs = baseline_pipeline.predict_proba(X_val)[:, 1]
    candidate_val_probs = candidate_pipeline.predict_proba(X_val)[:, 1]

    baseline_val_metrics = compute_evaluation_metrics(y_val.values, baseline_pipeline.predict(X_val), baseline_val_probs)
    candidate_val_metrics = compute_evaluation_metrics(y_val.values, candidate_pipeline.predict(X_val), candidate_val_probs)

    print(f"\nValidation ROC-AUC: Baseline={baseline_val_metrics.get('roc_auc'):.4f}, Candidate={candidate_val_metrics.get('roc_auc'):.4f}")

    # 6. Select model based on predeclared validation criterion (ROC-AUC on validation)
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

    # 7. Final evaluation on held-out test set with confidence intervals and subgroup analysis
    test_preds = selected_pipeline.predict(X_test)
    test_probs = selected_pipeline.predict_proba(X_test)[:, 1]

    # Subgroup analysis: by sex (0=female, 1=male)
    sex_groups = {
        "female": X_test['sex'] == 0,
        "male": X_test['sex'] == 1,
    }

    test_metrics = compute_evaluation_metrics(
        y_test.values, test_preds, test_probs,
        feature_groups=sex_groups, compute_ci=True
    )

    print("\nValidation Metrics (selected):", selected_val_metrics)
    print("Test Metrics:", test_metrics)

    # 8. Save model artifact
    version = "1.0.0"
    artifact_dir = Path(f"artifacts/cardiovascular/v{version}")
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifact_dir / "model_pipeline.joblib"

    joblib.dump(selected_pipeline, artifact_path)
    print(f"Saved model artifact to {artifact_path}")

    # Compute artifact SHA-256 hash
    with open(artifact_path, "rb") as f:
        artifact_hash = hashlib.sha256(f.read()).hexdigest()
    print(f"Artifact SHA-256: {artifact_hash}")

    # 9. Save metadata report with selection rationale
    report = {
        "domain_key": "cardiovascular",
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
            "missing_markers": ["?"],
            "features_with_missing": ["ca", "thal"],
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
    print("Cardiovascular model training complete successfully!")
    return artifact_path, artifact_hash, test_metrics


if __name__ == "__main__":
    train_cardiovascular_model()
