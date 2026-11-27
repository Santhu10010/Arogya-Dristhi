"""
Global Feature Importance View for About This Model.

Evaluator-facing global feature-importance display using registered model artifacts
and real, reproducible training split data.
"""

import streamlit as st
import numpy as np
import pandas as pd
from pathlib import Path
import joblib
import json

from src.healthintel.ui.components import card, alert
from src.healthintel.ui.theme import theme
from src.healthintel.services.model_registry import registry
from src.healthintel.domain.schemas import create_schema_from_manifest
from config.settings import settings


def render_global_feature_importance(module):
    """Render global feature importance view using real training data and SHAP mean absolute values."""
    colors = theme.colors
    spacing = theme.spacing
    typography = theme.typography

    artifact_uri = module.manifest.get("model", {}).get("artifact_uri", "")
    if not artifact_uri:
        return _render_unavailable(colors, typography, spacing, "Model artifact not registered.")

    parts = artifact_uri.split("/")
    if len(parts) < 2:
        return _render_unavailable(colors, typography, spacing, f"Artifact path malformed: {artifact_uri}")

    domain_key = parts[0]
    version = parts[1]
    artifact_path = settings.model_dir / domain_key / version / "model_pipeline.joblib"
    report_path = settings.model_dir / domain_key / version / "evaluation_report.json"

    if not artifact_path.exists() or not report_path.exists():
        return _render_unavailable(colors, typography, spacing, "Model artifact or evaluation report not found on disk.")

    try:
        pipeline = joblib.load(artifact_path)
        with open(report_path, "r", encoding="utf-8") as f:
            report_data = json.load(f)

        schema = create_schema_from_manifest(module.manifest)
        sorted_features = schema.get_sorted_features()
        feature_keys = [f["feature_key"] for f in sorted_features]
        feature_labels = {f["feature_key"]: f["display_label"] for f in sorted_features}

        classifier = pipeline.named_steps.get('classifier')
        training_samples = report_data.get("train_features_sample", [])
        if training_samples:
            X_train = pd.DataFrame(training_samples)
            for k in feature_keys:
                if k not in X_train.columns:
                    X_train[k] = np.nan
            X_train = X_train[feature_keys]
            X_trans = X_train
            imputer = pipeline.named_steps.get('imputer')
            scaler = pipeline.named_steps.get('scaler')
            if imputer:
                X_trans = pd.DataFrame(imputer.transform(X_trans), columns=feature_keys)
            if scaler:
                X_trans = pd.DataFrame(scaler.transform(X_trans), columns=feature_keys)

            import shap
            if hasattr(classifier, "feature_importances_"):
                explainer = shap.TreeExplainer(classifier)
                shap_vals = explainer.shap_values(X_trans)
                if isinstance(shap_vals, list):
                    sv = shap_vals[1]
                elif len(shap_vals.shape) == 3:
                    sv = shap_vals[:, :, 1]
                else:
                    sv = shap_vals
            elif hasattr(classifier, "coef_"):
                background = np.zeros((1, len(feature_keys)))
                explainer = shap.LinearExplainer(classifier, background)
                shap_vals = explainer.shap_values(X_trans)
                if isinstance(shap_vals, list):
                    sv = shap_vals[1]
                elif len(shap_vals.shape) == 3:
                    sv = shap_vals[:, :, 1]
                else:
                    sv = shap_vals
            else:
                return _render_unavailable(colors, typography, spacing, "Classifier does not support a documented feature-importance method.")

            mean_abs_shap = np.mean(np.abs(sv), axis=0)
            method_label = f"SHAP mean absolute values across {len(X_train)} stored training reference rows"
        elif hasattr(classifier, "feature_importances_"):
            # Lifestyle stores aggregate evaluation data only. Use the fitted
            # forest's native importances, which require no held-out records.
            mean_abs_shap = np.asarray(classifier.feature_importances_, dtype=float)
            method_label = "the fitted random forest's native impurity-based feature importance"
        else:
            return _render_unavailable(colors, typography, spacing, "No training reference sample or native feature-importance method is registered.")
        total_sum = np.sum(mean_abs_shap)
        if total_sum > 0:
            normalized = mean_abs_shap / total_sum
        else:
            normalized = mean_abs_shap

        importance_df = pd.DataFrame({
            "key": feature_keys,
            "Feature": [feature_labels.get(k, k) for k in feature_keys],
            "Importance": normalized,
            "MeanAbsSHAP": mean_abs_shap
        }).sort_values("Importance", ascending=False)

        bars_html = ""
        for _, row in importance_df.iterrows():
            pct = row["Importance"] * 100
            bars_html += f"""
            <div style="display: flex; align-items: center; margin-bottom: 6px;">
                <div style="width: 160px; font-size: 12px; margin-right: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="{row['Feature']}">
                    {row['Feature']}
                </div>
                <div style="flex-grow: 1; height: 16px; background: {colors['surface']}; border-radius: 2px; overflow: hidden;">
                    <div style="width: {pct:.1f}%; height: 100%; background: {colors['primary']};"></div>
                </div>
                <div style="width: 50px; font-size: 12px; text-align: right; margin-left: 8px;">
                    {pct:.1f}%
                </div>
            </div>
            """

        return f"""
        <div style="font-size: {typography['body']['size']};
                    line-height: {typography['body']['line_height']};
                    color: {colors['text']};">
            <p style="margin-bottom: {theme.get_spacing(3)};">
                Global feature importance computed using {method_label}. Values are relative within this model;
                they should not be compared across model domains.
            </p>

            <div style="margin-top: {theme.get_spacing(3)}; margin-bottom: {theme.get_spacing(4)};">
                {bars_html}
            </div>

            <div style="font-size: {typography['small']['size']};
                        color: {colors['text']};
                        margin-top: {theme.get_spacing(3)};">
                <strong>Interpretation notes:</strong>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Shows which features were most influential <em>overall</em> across the training cohort.</li>
                    <li>Method depends on stored training reference data. Lifestyle uses native forest importance because its report stores aggregates only; no held-out cohort rows are accessed.</li>
                    <li>Distinguished from local per-prediction explanations (Explanation Method section).</li>
                    <li>Does not imply causality, medical reasoning, or feature ranking for individual patient predictions.</li>
                </ul>
            </div>
        </div>
        """

    except Exception as e:
        return _render_unavailable(colors, typography, spacing, "An error occurred during global feature importance computation.")


def _render_unavailable(colors, typography, spacing, reason):
    """Render fail-safe unavailable state."""
    return f"""
    <div style="font-size: {typography['body']['size']};
                line-height: {typography['body']['line_height']};
                color: {colors['text']};">
        <p><strong>Global feature importance unavailable.</strong></p>
        <p style="margin-top: {theme.get_spacing(2)}; color: {colors['warning']};">
            Reason: {reason}
        </p>
        <p style="margin-top: {theme.get_spacing(2)}; font-size: {typography['small']['size']};">
            Feature importance computation requires a verified model artifact, training dataset split, and compatible explainer.
        </p>
    </div>
    """
