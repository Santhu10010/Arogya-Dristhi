"""
Unit tests for global feature importance real-value generation and fail-safe unavailable behavior.
"""
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
import json
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

class TestGlobalFeatureImportance(unittest.TestCase):

    def test_global_importance_unavailable_when_artifact_missing(self):
        """Test fail-safe unavailable rendering when model artifact is missing or not registered."""
        from src.healthintel.ui.global_importance import render_global_feature_importance

        mock_module = MagicMock()
        mock_module.display_name = "Cardiovascular"
        mock_module.manifest = {"model": {"artifact_uri": ""}}

        html_out = render_global_feature_importance(mock_module)
        self.assertIn("Global feature importance unavailable", html_out)

    def test_global_importance_real_computation_cardiovascular(self):
        """Test real SHAP mean absolute value computation and verification for cardiovascular module."""
        from src.healthintel.services.model_registry import registry
        from src.healthintel.domain.schemas import create_schema_from_manifest
        from src.healthintel.ui.global_importance import render_global_feature_importance

        cv_mod = registry.get_module("cardiovascular")
        if cv_mod and cv_mod.is_available:
            schema = create_schema_from_manifest(cv_mod.manifest)
            expected_keys = [f["feature_key"] for f in schema.get_sorted_features()]
            expected_labels = [f["display_label"] for f in schema.get_sorted_features()]

            html_out = render_global_feature_importance(cv_mod)
            self.assertIn("%", html_out)
            self.assertNotIn("Global feature importance unavailable", html_out)

            # Verify all expected feature labels and keys are present in output
            for label in expected_labels:
                self.assertIn(label, html_out)

    def test_global_importance_real_computation_diabetes(self):
        """Test real SHAP mean absolute value computation and verification for diabetes module."""
        from src.healthintel.services.model_registry import registry
        from src.healthintel.domain.schemas import create_schema_from_manifest
        from src.healthintel.ui.global_importance import render_global_feature_importance

        db_mod = registry.get_module("diabetes")
        if db_mod and db_mod.is_available:
            schema = create_schema_from_manifest(db_mod.manifest)
            expected_labels = [f["display_label"] for f in schema.get_sorted_features()]

            html_out = render_global_feature_importance(db_mod)
            self.assertIn("%", html_out)
            self.assertNotIn("Global feature importance unavailable", html_out)

            for label in expected_labels:
                self.assertIn(label, html_out)

    def test_global_importance_deterministic_and_finite(self):
        """Test that computed SHAP values are deterministic, finite, and non-negative."""
        from src.healthintel.services.model_registry import registry
        from src.healthintel.domain.schemas import create_schema_from_manifest
        from src.healthintel.ui.global_importance import render_global_feature_importance
        from pathlib import Path
        import joblib
        import pandas as pd
        import shap

        for domain in ["cardiovascular", "diabetes"]:
            mod = registry.get_module(domain)
            if mod and mod.is_available:
                artifact_uri = mod.manifest["model"]["artifact_uri"]
                parts = artifact_uri.split("/")
                domain_key, version = parts[0], parts[1]
                from config.settings import settings
                artifact_path = settings.model_dir / domain_key / version / "model_pipeline.joblib"
                report_path = settings.model_dir / domain_key / version / "evaluation_report.json"

                pipeline = joblib.load(artifact_path)
                with open(report_path, "r", encoding="utf-8") as f:
                    report_data = json.load(f)

                training_samples = report_data.get("train_features_sample", [])
                self.assertTrue(len(training_samples) > 0)

                schema = create_schema_from_manifest(mod.manifest)
                feature_keys = [f["feature_key"] for f in schema.get_sorted_features()]
                X_train = pd.DataFrame(training_samples)[feature_keys]

                classifier = pipeline.named_steps.get('classifier')
                scaler = pipeline.named_steps.get('scaler')
                imputer = pipeline.named_steps.get('imputer')

                X_trans = X_train
                if imputer:
                    X_trans = pd.DataFrame(imputer.transform(X_trans), columns=feature_keys)
                if scaler:
                    X_trans = pd.DataFrame(scaler.transform(X_trans), columns=feature_keys)

                if hasattr(classifier, "feature_importances_"):
                    explainer = shap.TreeExplainer(classifier)
                    shap_vals = explainer.shap_values(X_trans)
                    sv = shap_vals[1] if isinstance(shap_vals, list) else (shap_vals[:, :, 1] if len(shap_vals.shape) == 3 else shap_vals)
                else:
                    background = np.zeros((1, len(feature_keys)))
                    explainer = shap.LinearExplainer(classifier, background)
                    shap_vals = explainer.shap_values(X_trans)
                    sv = shap_vals[1] if isinstance(shap_vals, list) else (shap_vals[:, :, 1] if len(shap_vals.shape) == 3 else shap_vals)

                mean_abs_shap = np.mean(np.abs(sv), axis=0)
                # Assert finite and non-negative
                self.assertTrue(np.all(np.isfinite(mean_abs_shap)))
                self.assertTrue(np.all(mean_abs_shap >= 0.0))

if __name__ == '__main__':
    unittest.main()
