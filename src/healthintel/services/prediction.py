"""
Arogya Dristhi Prediction Service.

Loads approved module pipelines, validates inputs against schema,
and executes predictions and explanations.
Follows ARCHITECTURE.md and PRD requirements.
"""
import joblib
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
try:
    import pandas as pd
    import numpy as np
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    pd = None
    np = None

from src.healthintel.services.model_registry import registry
from src.healthintel.services.study_comparison import compare_with_study
from src.healthintel.domain.schemas import create_schema_from_manifest
from config.settings import settings


class PredictionService:
    """Service for running predictions and explanations."""

    def __init__(self):
        self._loaded_pipelines: Dict[str, Any] = {}

    def _load_pipeline(self, domain_key: str):
        """Load and cache model pipeline for a domain."""
        if domain_key in self._loaded_pipelines:
            return self._loaded_pipelines[domain_key]

        module = registry.get_module(domain_key)
        if not module or not module.is_available:
            raise ValueError(f"Module {domain_key} is not available for prediction.")

        artifact_uri = module.manifest["model"].get("artifact_uri")
        if not artifact_uri:
            raise ValueError(f"No artifact URI specified for {domain_key}.")

        artifact_path = settings.model_dir / artifact_uri
        if not artifact_path.exists():
            raise FileNotFoundError(f"Model artifact not found at {artifact_path}")

        pipeline = joblib.load(artifact_path)
        self._loaded_pipelines[domain_key] = pipeline
        return pipeline

    def predict(self, domain_key: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate inputs against domain schema, run prediction, and generate explanation.
        """
        module = registry.get_module(domain_key)
        if not module:
            raise ValueError(f"Unknown domain: {domain_key}")

        if not module.is_available:
            raise ValueError(f"Module {domain_key} is not available. Evidence gate or artifact missing.")

        # 1. Validate inputs using schema
        schema = create_schema_from_manifest(module.manifest)
        validation_errors = schema.validate_inputs(inputs)
        if validation_errors:
            raise ValueError(f"Input validation failed: {validation_errors}")

        # 2. Load pipeline
        pipeline = self._load_pipeline(domain_key)

        # 3. Prepare feature DataFrame in correct order
        sorted_features = schema.get_sorted_features()
        feature_keys = [f["feature_key"] for f in sorted_features]

        # Extract values in correct order
        row_data = {k: inputs.get(k) for k in feature_keys}
        X = pd.DataFrame([row_data])

        # 4. Run prediction
        model_config = module.manifest.get("model", {})
        output_kind = model_config.get("output_kind", "score")

        if hasattr(pipeline, "predict_proba"):
            probs = pipeline.predict_proba(X)
            score = float(probs[0][1])  # probability of positive class
        else:
            preds = pipeline.predict(X)
            score = float(preds[0])

        # 5. Generate SHAP explanation if supported
        explanation = self._generate_explanation(domain_key, pipeline, X, feature_keys, score)
        if not explanation.get("features") or "error" in explanation:
            raise ValueError("Explanation generation failed safely. Prediction unavailable without verified feature contributions.")
        lime_explanation = self._generate_lime_explanation(domain_key, pipeline, X, feature_keys)

        # 6. Format result
        # PRD FR-4 / AGENTS.md: display a probability only if calibration
        # has been evaluated and documented.  Both current manifests set
        # probability_calibrated: false, so the output is a model score.
        is_calibrated = model_config.get("probability_calibrated", False)
        if is_calibrated:
            output_label = "Model probability"
        else:
            output_label = "Model score"

        result = {
            "domain_key": domain_key,
            "model_version": module.model_version,
            "target_name": module.target.get("name"),
            "output": {
                "value": round(score, 4),
                "label": output_label,
                "calibrated": is_calibrated,
            },
            "values_used": inputs,
            "study_comparison": compare_with_study(domain_key, model_config.get("artifact_sha256"), score),
            "explanation": explanation,
            "lime_explanation": lime_explanation,
            "limitations": module.limitations,
        }

        return result

    def _generate_explanation(self, domain_key: str, pipeline: Any, X: Any, feature_keys: List[str], score: float) -> Dict[str, Any]:
        """Generate SHAP explanation for model prediction."""
        try:
            import shap
            classifier = pipeline.named_steps.get('classifier')
            scaler = pipeline.named_steps.get('scaler')
            imputer = pipeline.named_steps.get('imputer')

            # Transform X through imputer and scaler
            X_trans = X
            if imputer:
                X_trans = pd.DataFrame(imputer.transform(X_trans), columns=feature_keys)
            if scaler:
                X_trans = pd.DataFrame(scaler.transform(X_trans), columns=feature_keys)

            from sklearn.ensemble import HistGradientBoostingClassifier
            if classifier and (hasattr(classifier, "feature_importances_") or isinstance(classifier, HistGradientBoostingClassifier)):
                # Use TreeExplainer for tree models
                explainer = shap.TreeExplainer(classifier)
                shap_values = explainer.shap_values(X_trans)

                # Handle binary classification shap values format (list or 3D array)
                if isinstance(shap_values, list):
                    sv = shap_values[1][0]  # positive class
                elif len(shap_values.shape) == 3:
                    sv = shap_values[0, :, 1]
                else:
                    sv = shap_values[0]

                features_contrib = []
                for i, key in enumerate(feature_keys):
                    contrib = float(sv[i])
                    direction = "increased_model_output" if contrib > 0 else "decreased_model_output"
                    features_contrib.append({
                        "feature_key": key,
                        "direction": direction,
                        "contribution": round(contrib, 4)
                    })

                # Sort by absolute contribution magnitude
                features_contrib.sort(key=lambda x: abs(x["contribution"]), reverse=True)

                return {
                    "method": "SHAP",
                    "scope": "This model output only; not causal.",
                    "features": features_contrib
                }
            elif classifier and hasattr(classifier, "coef_"):
                # Use LinearExplainer for linear models (LogisticRegression) on standardized space (zero background vector)
                background = np.zeros((1, len(feature_keys)))
                explainer = shap.LinearExplainer(classifier, background)
                shap_values = explainer.shap_values(X_trans)

                if isinstance(shap_values, list):
                    sv = shap_values[1][0]  # positive class
                elif len(shap_values.shape) == 3:
                    sv = shap_values[0, :, 1]
                elif len(shap_values.shape) == 2:
                    sv = shap_values[0]
                else:
                    sv = shap_values

                # Validate shape and finite values
                if sv is None or len(sv) != len(feature_keys):
                    raise ValueError("Invalid SHAP values shape for LinearExplainer.")
                if not np.all(np.isfinite(sv)):
                    raise ValueError("Non-finite SHAP values detected.")

                # Check additivity against classifier.decision_function if available
                if hasattr(classifier, "decision_function"):
                    dec_val = classifier.decision_function(X_trans)
                    if isinstance(dec_val, np.ndarray):
                        dec_val = float(dec_val.ravel()[0])
                    expected_sum = float(np.sum(sv)) + float(explainer.expected_value)
                    if not np.isclose(expected_sum, dec_val, atol=1e-3, rtol=1e-3):
                        raise ValueError(f"SHAP additivity check failed: sum({expected_sum}) != decision_function({dec_val})")
                else:
                    raise ValueError("Classifier lacks decision_function for additivity verification.")

                features_contrib = []
                for i, key in enumerate(feature_keys):
                    contrib = float(sv[i])
                    direction = "increased_model_output" if contrib > 0 else ("decreased_model_output" if contrib < 0 else "neutral")
                    features_contrib.append({
                        "feature_key": key,
                        "direction": direction,
                        "contribution": round(contrib, 4)
                    })

                # Allow legitimate all-zero baseline explanations while preserving fail-closed behavior for empty or corrupted results.
                if not features_contrib:
                    raise ValueError("Empty feature contributions.")

                features_contrib.sort(key=lambda x: abs(x["contribution"]), reverse=True)

                return {
                    "method": "SHAP",
                    "scope": "Explains log-odds output space relative to standardized zero baseline (mean reference). Not causal.",
                    "features": features_contrib
                }
        except Exception:
            # Fallback per instructions: do not present neutral or fabricated contributions when SHAP fails.
            return {
                "method": "SHAP",
                "scope": "Explanation unavailable due to model or explainer error.",
                "features": [],
                "error": "Explanation generation failed safely."
            }

    def _generate_lime_explanation(self, domain_key: str, pipeline: Any, X: Any, feature_keys: List[str]) -> Dict[str, Any]:
        """Generate a secondary LIME explanation using the recorded training split."""
        unavailable = {
            "method": "LIME",
            "scope": "Approximate local surrogate weights for the positive-class model score. Results can vary with neighborhood sampling and nearby inputs; not causal.",
            "features": [],
            "error": "LIME explanation unavailable.",
        }
        try:
            from lime.lime_tabular import LimeTabularExplainer

            if domain_key not in {"cardiovascular", "diabetes", "lifestyle"}:
                return unavailable

            module = registry.get_module(domain_key)
            artifact_uri = module.manifest.get("model", {}).get("artifact_uri") if module else None
            if not artifact_uri:
                return unavailable
            report_path = (settings.model_dir / artifact_uri).parent / "evaluation_report.json"
            with report_path.open("r", encoding="utf-8") as report_file:
                training_rows = json.load(report_file).get("train_features_sample")
            if not isinstance(training_rows, list) or len(training_rows) < 2:
                return unavailable

            training_frame = pd.DataFrame(training_rows)
            if any(key not in training_frame.columns for key in feature_keys):
                return unavailable
            training_frame = training_frame[feature_keys]

            schema = create_schema_from_manifest(module.manifest)
            sorted_features = schema.get_sorted_features()
            if [feature["feature_key"] for feature in sorted_features] != feature_keys:
                return unavailable

            imputer = pipeline.named_steps.get("imputer")
            if imputer is not None:
                training_frame = pd.DataFrame(imputer.transform(training_frame), columns=feature_keys)
            training_data = training_frame.to_numpy(dtype=float)
            instance = X.loc[:, feature_keys].to_numpy(dtype=float)[0]
            if training_data.ndim != 2 or training_data.shape[1] != len(feature_keys):
                return unavailable
            if not np.all(np.isfinite(training_data)) or not np.all(np.isfinite(instance)):
                return unavailable

            classifier = pipeline.named_steps.get("classifier")
            classes = list(classifier.classes_)
            positive_class_index = classes.index(1)
            categorical_features = [
                index for index, feature in enumerate(sorted_features)
                if feature.get("data_type") == "category"
            ]

            def predict_probabilities(rows):
                rows = np.asarray(rows, dtype=float)
                if rows.ndim != 2 or rows.shape[1] != len(feature_keys):
                    raise ValueError("Invalid LIME neighborhood shape.")
                probabilities = np.asarray(
                    pipeline.predict_proba(pd.DataFrame(rows, columns=feature_keys)),
                    dtype=float,
                )
                if (probabilities.ndim != 2 or probabilities.shape[0] != rows.shape[0]
                        or probabilities.shape[1] != len(classes)
                        or not np.all(np.isfinite(probabilities))):
                    raise ValueError("Invalid LIME prediction output.")
                return probabilities

            explainer = LimeTabularExplainer(
                training_data,
                feature_names=feature_keys,
                categorical_features=categorical_features,
                mode="classification",
                feature_selection="none",
                random_state=42,
            )
            local_exp = explainer.explain_instance(
                instance,
                predict_probabilities,
                labels=(positive_class_index,),
                num_features=len(feature_keys),
                num_samples=5000,
            ).as_map().get(positive_class_index)
            if not local_exp:
                return unavailable

            weights = dict(local_exp)
            if set(weights) != set(range(len(feature_keys))):
                return unavailable
            features = []
            for index, key in enumerate(feature_keys):
                weight = float(weights[index])
                if not np.isfinite(weight):
                    return unavailable
                features.append({
                    "feature_key": key,
                    "direction": "increased_model_output" if weight > 0 else (
                        "decreased_model_output" if weight < 0 else "neutral"
                    ),
                    "contribution": round(weight, 4),
                })

            result = {**unavailable, "features": features}
            result.pop("error")
            return result
        except Exception:
            return unavailable


# Global prediction service instance
prediction_service = PredictionService()
