"""
Lifestyle Model Training Script.

Trains a leakage-safe scikit-learn pipeline on NHANES 2021-2023 lifestyle data,
evaluates on a held-out test set with confidence intervals and subgroup analysis,
saves evaluation report JSON and model artifact .joblib.
Does NOT use synthetic fallback data; stops with a clear error if CDC files cannot be downloaded or parsed.
Does NOT modify or approve release gate / manifest in production.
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
from src.healthintel.domain.lifestyle_parser import parse_nhanes_lifestyle_data


def train_lifestyle_model(output_dir_override=None):
    print("Starting Lifestyle model training...")

    # 1. Load and parse dataset (No synthetic fallback allowed)
    try:
        df = parse_nhanes_lifestyle_data()
    except Exception as e:
        print(f"Error loading NHANES data: {e}. Stopping training with clear error (synthetic fallback disabled).")
        raise RuntimeError(f"Training failed: Could not load valid NHANES 2021-2023 data: {e}")

    print(f"Loaded dataset with shape {df.shape}")
    feature_cols = [
        'age',
        'sex',
        'moderate_activity_minutes_week',
        'vigorous_activity_minutes_week',
        'sedentary_minutes_day',
        'current_smoker'
    ]

    # Ensure SEQN and sleep variables are strictly excluded from inputs
    for col in feature_cols:
        if 'sleep' in col.lower() or 'sld' in col.lower() or 'seqn' in col.lower():
            raise ValueError(f"Target leakage prevention error: prohibited column '{col}' found in model features.")

    X = df[feature_cols]
    y = df['target']

    print(f"Target distribution:\n{y.value_counts().to_dict()}")

    # 2. Create leakage-safe splits (seed 42)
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

    # 5. Evaluate on validation set using ROC-AUC
    baseline_val_probs = baseline_pipeline.predict_proba(X_val)[:, 1]
    candidate_val_probs = candidate_pipeline.predict_proba(X_val)[:, 1]

    baseline_val_metrics = compute_evaluation_metrics(y_val.values, baseline_pipeline.predict(X_val), baseline_val_probs)
    candidate_val_metrics = compute_evaluation_metrics(y_val.values, candidate_pipeline.predict(X_val), candidate_val_probs)

    print(f"\nValidation ROC-AUC: Baseline={baseline_val_metrics.get('roc_auc'):.4f}, Candidate={candidate_val_metrics.get('roc_auc'):.4f}")

    # 6. Select model
    if (candidate_val_metrics.get('roc_auc') or 0) >= (baseline_val_metrics.get('roc_auc') or 0):
        selected_pipeline = candidate_pipeline
        selected_name = "RandomForestClassifier"
        selected_val_metrics = candidate_val_metrics
    else:
        selected_pipeline = baseline_pipeline
        selected_name = "LogisticRegression"
        selected_val_metrics = baseline_val_metrics

    print(f"Selected model: {selected_name}")

    # 7. Evaluate on held-out test set with confidence intervals and subgroup analysis
    test_probs = selected_pipeline.predict_proba(X_test)[:, 1]
    test_preds = selected_pipeline.predict(X_test)

    subgroups = {
        "age_18_39": (X_test['age'] >= 18) & (X_test['age'] <= 39),
        "age_40_59": (X_test['age'] >= 40) & (X_test['age'] <= 59),
        "age_60_plus": (X_test['age'] >= 60),
        "sex_female": (X_test['sex'] == 0),
        "sex_male": (X_test['sex'] == 1),
    }

    test_metrics = compute_evaluation_metrics(
        y_test.values, test_preds, test_probs,
        feature_groups=subgroups, compute_ci=True
    )

    print(f"\nHeld-out Test Metrics for Lifestyle ({selected_name}):")
    for k, v in test_metrics.items():
        if not isinstance(v, dict):
            print(f"  {k}: {v}")

    # 8. Save artifact
    output_dir = Path(output_dir_override) if output_dir_override else Path("artifacts/lifestyle/v1.0.0")
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = output_dir / "model_pipeline.joblib"
    joblib.dump(selected_pipeline, artifact_path)

    # Compute SHA256 checksum
    with open(artifact_path, "rb") as f:
        artifact_sha256 = hashlib.sha256(f.read()).hexdigest()

    print(f"Saved model artifact to {artifact_path} (SHA256: {artifact_sha256[:12]}...)")

    # Save evaluation report JSON
    eval_report = {
        "domain_key": "lifestyle",
        "version": "1.0.0",
        "algorithm": selected_name,
        "model_selection": {
            "baseline": "LogisticRegression",
            "candidate": "RandomForestClassifier",
            "validation_criterion": "ROC-AUC on validation set",
            "selected": selected_name,
            "baseline_val_roc_auc": baseline_val_metrics.get('roc_auc'),
            "candidate_val_roc_auc": candidate_val_metrics.get('roc_auc'),
        },
        "validation_metrics": selected_val_metrics,
        "test_metrics": test_metrics,
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
        "random_seed": 42,
        "artifact_sha256": artifact_sha256,
        "provenance": "NHANES 2021-2023 (DEMO, SLQ, PAQ, SMQ)",
    }
    eval_path = output_dir / "evaluation_report.json"
    with open(eval_path, "w", encoding="utf-8") as f:
        json.dump(eval_report, f, indent=2)
    print(f"Saved evaluation report to {eval_path}")
    print("Training completed. Note: Manifest gating remains active (evidence_gate.active: true, review decision: in_progress).")
    return str(artifact_path), artifact_sha256, test_metrics


if __name__ == "__main__":
    train_lifestyle_model()
