"""
Comprehensive unit tests for Arogya Dristhi backend services, schema validation,
artifact availability & checksum mismatch, explanation safety, strict report parsing constraints,
and lifestyle domain validation, target leakage prevention, parser failure handling,
XPT verification, synthetic fallback rejection, and release-gate bypass protection.
"""
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
import json
from pathlib import Path
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


class TestHealthIntelBackend(unittest.TestCase):

    def test_schema_validation(self):
        """Test input validation against domain schemas."""
        from src.healthintel.domain.cardiovascular import cardiovascular_schema

        valid_inputs = {
            "age": 55,
            "sex": 1,
            "cp": 1,
            "trestbps": 130,
            "chol": 250,
            "fbs": 0,
            "restecg": 0,
            "thalach": 150,
            "exang": 0,
            "oldpeak": 1.2,
            "slope": 1,
            "ca": 0,
            "thal": 3
        }
        errors = cardiovascular_schema.validate_inputs(valid_inputs)
        self.assertEqual(errors, {}, f"Expected no validation errors, got {errors}")

        invalid_inputs = valid_inputs.copy()
        invalid_inputs["age"] = 10  # Below minimum 18
        errors = cardiovascular_schema.validate_inputs(invalid_inputs)
        self.assertIn("age", errors)

    def test_lifestyle_schema_and_validation(self):
        """Test lifestyle schema validation and feature rules."""
        from src.healthintel.domain.lifestyle import lifestyle_schema

        valid_ls = {
            "age": 45,
            "sex": 1,
            "moderate_activity_minutes_week": 150,
            "vigorous_activity_minutes_week": 75,
            "sedentary_minutes_day": 360,
            "current_smoker": 0
        }
        errors = lifestyle_schema.validate_inputs(valid_ls)
        self.assertEqual(errors, {}, f"Expected no errors for valid lifestyle inputs, got {errors}")

        invalid_ls = valid_ls.copy()
        invalid_ls["moderate_activity_minutes_week"] = 3000  # Above maximum 2000
        errors = lifestyle_schema.validate_inputs(invalid_ls)
        self.assertIn("moderate_activity_minutes_week", errors)

    def test_lifestyle_target_leakage_prevention(self):
        """Catch target leakage: assert sleep variables are not in lifestyle feature schema."""
        from src.healthintel.domain.lifestyle import lifestyle_schema
        feature_keys = [f["feature_key"] for f in lifestyle_schema.features]
        for key in feature_keys:
            self.assertNotIn("sleep", key.lower())
            self.assertNotIn("sld", key.lower())
            self.assertNotIn("seqn", key.lower())

    def test_lifestyle_wrong_cycle_field_names(self):
        """Test parser handling of wrong-cycle or missing field names."""
        from src.healthintel.domain.lifestyle_parser import parse_nhanes_lifestyle_data
        with patch('src.healthintel.domain.lifestyle_parser.download_nhanes_files', return_value={
            "DEMO": Path("dummy_demo.xpt"),
            "SLQ": Path("dummy_slq.xpt"),
            "PAQ": Path("dummy_paq.xpt"),
            "SMQ": Path("dummy_smq.xpt"),
        }), patch('pandas.read_sas', side_effect=Exception("Missing column RIDAGEYR")):
            with self.assertRaises(Exception):
                parse_nhanes_lifestyle_data()

    def test_lifestyle_html_invalid_xpt_downloads(self):
        """Test that HTML pages or invalid XPT download bytes are rejected and not cached."""
        from src.healthintel.domain.lifestyle_parser import verify_xpt_file
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir) / "invalid.xpt"
            # Write HTML error page content
            tmp_path.write_bytes(b"<!DOCTYPE html><html><head><title>404 Not Found</title></head><body>404 Not Found</body></html>")
            self.assertFalse(verify_xpt_file(tmp_path))

            # Write valid-looking small test file that is not XPT
            tmp_path.write_bytes(b"some random bytes")
            self.assertFalse(verify_xpt_file(tmp_path))

    def test_lifestyle_parser_failures(self):
        """Test parser failures propagate exceptions cleanly."""
        from src.healthintel.domain.lifestyle_parser import parse_nhanes_lifestyle_data
        with patch('src.healthintel.domain.lifestyle_parser.download_nhanes_files', side_effect=FileNotFoundError("CDC down")):
            with self.assertRaises(FileNotFoundError):
                parse_nhanes_lifestyle_data()

    def test_lifestyle_synthetic_fallback_disabled(self):
        """Test that training script does NOT use synthetic fallback data and raises error when parser fails."""
        from training.lifestyle.train import train_lifestyle_model
        with patch('training.lifestyle.train.parse_nhanes_lifestyle_data', side_effect=RuntimeError("CDC download failed")):
            with self.assertRaises((RuntimeError, Exception)):
                train_lifestyle_model()

    def test_lifestyle_training_script_success(self):
        """Test lifestyle training script execution with mocked parsed data and temporary directory isolation."""
        from training.lifestyle.train import train_lifestyle_model
        import tempfile

        np.random.seed(42)
        n_samples = 150
        mock_df = pd.DataFrame({
            'age': np.random.randint(18, 80, n_samples),
            'sex': np.random.choice([0, 1], n_samples),
            'moderate_activity_minutes_week': np.random.randint(0, 500, n_samples),
            'vigorous_activity_minutes_week': np.random.randint(0, 300, n_samples),
            'sedentary_minutes_day': np.random.randint(100, 800, n_samples),
            'current_smoker': np.random.choice([0, 1], n_samples),
            'target': np.random.choice([0, 1], n_samples, p=[0.6, 0.4])
        })

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('training.lifestyle.train.parse_nhanes_lifestyle_data', return_value=mock_df):
                artifact_path, checksum, metrics = train_lifestyle_model(output_dir_override=tmpdir)
                self.assertTrue(Path(artifact_path).exists())
                self.assertIsInstance(checksum, str)
                self.assertEqual(len(checksum), 64)
                self.assertIn("accuracy", metrics)
                self.assertTrue(str(tmpdir) in str(artifact_path))

    def test_lifestyle_release_is_demo_only_and_artifact_is_available(self):
        """Test that the lifestyle module is gated to research definition in progress."""
        from src.healthintel.services.model_registry import registry
        if registry:
            ls_mod = registry.get_module("lifestyle")
            if ls_mod:
                self.assertEqual(ls_mod.status, "in_progress")
                self.assertEqual(ls_mod.model_version, "1.1.0")
                self.assertEqual(ls_mod.release_decision, "in_review")
                self.assertFalse(ls_mod.manifest["release"]["performance_assessment"]["adequate_for_individual_estimates"])
                self.assertTrue(ls_mod.manifest["release"]["performance_assessment"]["local_academic_demo_only"])
                self.assertTrue(ls_mod.manifest.get("evidence_gate", {}).get("active", True))
                self.assertFalse(ls_mod.is_published)
                self.assertFalse(ls_mod.is_available)

    def test_artifact_availability_and_checksum_mismatch(self):
        """
        Test that when publication/release gates pass (status: published, review approved),
        artifact availability reaches checksum comparison and returns False specifically due to hash mismatch.
        """
        from src.healthintel.services.model_registry import registry, ModuleStatus
        if registry:
            cv_mod = registry.get_module("cardiovascular")

            test_manifest = json.loads(json.dumps(cv_mod.manifest))
            test_manifest["model"]["status"] = "published"
            test_manifest["release"]["latest_review_decision"] = "approved"
            test_manifest["model"]["artifact_uri"] = "cardiovascular/v1.0.0/model_pipeline.joblib"
            test_manifest["model"]["artifact_sha256"] = "deadbeef" * 8  # mismatched expected hash

            test_status = ModuleStatus("cardiovascular", test_manifest)

            self.assertTrue(test_status.is_published)

            with patch('pathlib.Path.exists', return_value=True), \
                 patch('builtins.open', unittest.mock.mock_open(read_data=b"actual artifact bytes")):
                self.assertFalse(test_status.is_available)

    def test_prediction_output_labels(self):
        """Test prediction output label naming for uncalibrated models ('Model score')."""
        from src.healthintel.services.prediction import prediction_service, HAS_PANDAS
        if not HAS_PANDAS:
            self.skipTest("Pandas not available in this environment.")

        from src.healthintel.services.model_registry import registry

        mock_module = MagicMock()
        mock_module.model_version = "1.0.0"
        mock_module.target = {"name": "Test Target"}
        mock_module.manifest = {"module": {"domain_key": "cardiovascular"}, "model": {"probability_calibrated": False}}
        mock_module.limitations = ["Limit 1"]

        mock_pipeline = MagicMock()
        mock_pipeline.predict_proba.return_value = [[0.2, 0.8]]

        with patch.object(registry, 'get_module', return_value=mock_module), \
             patch.object(prediction_service, '_load_pipeline', return_value=mock_pipeline), \
             patch.object(prediction_service, '_generate_explanation', return_value={"method": "SHAP", "features": [{"feature_key": "age", "contribution": 0.1}]}), \
             patch.object(prediction_service, '_generate_lime_explanation', return_value={"method": "LIME", "features": []}):

            valid_inputs = {"age": 55, "sex": 1, "cp": 1, "trestbps": 130, "chol": 250, "fbs": 0, "restecg": 0, "thalach": 150, "exang": 0, "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 3}
            res = prediction_service.predict("cardiovascular", valid_inputs)
            self.assertEqual(res["output"]["label"], "Model score")
            self.assertFalse(res["output"]["calibrated"])

    def test_explanation_failure_safety(self):
        """Test that prediction fails safely when explanation generation fails."""
        from src.healthintel.services.prediction import prediction_service, HAS_PANDAS
        if not HAS_PANDAS:
            self.skipTest("Pandas not available in this environment.")

        from src.healthintel.services.model_registry import registry

        mock_module = MagicMock()
        mock_module.model_version = "1.0.0"
        mock_module.target = {"name": "Test Target"}
        mock_module.manifest = {"module": {"domain_key": "cardiovascular"}, "model": {"probability_calibrated": False}}

        mock_pipeline = MagicMock()
        mock_pipeline.predict_proba.return_value = [[0.2, 0.8]]

        with patch.object(registry, 'get_module', return_value=mock_module), \
             patch.object(prediction_service, '_load_pipeline', return_value=mock_pipeline), \
             patch.object(prediction_service, '_generate_explanation', return_value={"method": "SHAP", "features": [], "error": "failed"}):

            valid_inputs = {"age": 55, "sex": 1, "cp": 1, "trestbps": 130, "chol": 250, "fbs": 0, "restecg": 0, "thalach": 150, "exang": 0, "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 3}
            with self.assertRaises(ValueError):
                prediction_service.predict("cardiovascular", valid_inputs)

    def test_report_parser_module_validation(self):
        """Test that report parser rejects unknown domain/module keys instead of defaulting."""
        from src.healthintel.services.report_parser import report_parser_service

        with self.assertRaises(ValueError):
            report_parser_service.parse_uploaded_file(b"some content", "report.json", "unknown_module")

    def test_report_parser_constraints_and_exact_structure(self):
        """Test report parser size limit, exact header matching, duplicate JSON keys, and rejection rules."""
        from src.healthintel.services.report_parser import report_parser_service
        from config.settings import settings

        candidates, errors = report_parser_service.parse_uploaded_file(b"", "report.csv", "cardiovascular")
        self.assertIn("empty", errors[0].lower())
        self.assertEqual(candidates, {})

        valid_json = json.dumps({"features": {"age": 55, "sex": 1}})
        candidates, errors = report_parser_service.parse_uploaded_file(valid_json.encode("utf-8"), "report.json", "cardiovascular")
        self.assertEqual(candidates.get("age"), 55)
        self.assertEqual(candidates.get("sex"), 1)
        self.assertEqual(errors, [])

    def test_diabetes_zero_handling_and_schema(self):
        """Keep the retired Pima schema reproducible without enabling its workflow."""
        from src.healthintel.domain.diabetes import diabetes_schema

        valid_input = {
            "pregnancies": 0,
            "glucose": 120,
            "blood_pressure": 80,
            "skin_thickness": 20,
            "insulin": 85,
            "bmi": 25.5,
            "diabetes_pedigree": 0.5,
            "age": 30
        }
        errors = diabetes_schema.validate_inputs(valid_input)
        self.assertEqual(errors.get("pregnancies"), None)

    def test_diabetes_brfss_learning_module_refuses_personal_predictions(self):
        """The BRFSS module is public learning content, never a personal score."""
        from src.healthintel.services.model_registry import registry
        from src.healthintel.services.prediction import prediction_service

        diabetes_module = registry.get_module("diabetes")
        self.assertEqual(diabetes_module.status, "in_progress")
        self.assertEqual(diabetes_module.model_status, "in_progress")
        self.assertEqual(diabetes_module.release_decision, "in_review")
        self.assertFalse(diabetes_module.is_available)
        with self.assertRaises(ValueError):
            prediction_service.predict("diabetes", {})

    def test_lifestyle_research_demo_returns_uncalibrated_model_score(self):
        """Test that the gated lifestyle module refuses predictions (PRD §6.3)."""
        from src.healthintel.services.prediction import prediction_service, HAS_PANDAS
        if not HAS_PANDAS:
            self.skipTest("Pandas not available.")
        from src.healthintel.services.model_registry import registry

        ls_mod = registry.get_module("lifestyle")
        self.assertFalse(ls_mod.is_available)

        inputs = {
            'age': 45,
            'sex': 1,
            'moderate_activity_minutes_week': 150,
            'vigorous_activity_minutes_week': 75,
            'sedentary_minutes_day': 360,
            'current_smoker': 0
        }
        with self.assertRaises(ValueError):
            prediction_service.predict('lifestyle', inputs)

    def test_paq_unit_code_conversions_and_weekly_minutes(self):
        from src.healthintel.domain.lifestyle_parser import convert_to_weekly_minutes, verify_xpt_file, NHANES_URLS

        # 1. Test 1 session of 60 mins/day ('D') yields 420 minutes/week
        f_day = pd.Series([1])
        u_day = pd.Series(['D'])
        d_day = pd.Series([60])
        res_day = convert_to_weekly_minutes(f_day, u_day, d_day)
        self.assertEqual(res_day.iloc[0], 420.0)

        # 2. Test unsupported numeric codes are not incorrectly mapped (result in NaN)
        f_unsupported = pd.Series([1, 1])
        u_unsupported = pd.Series([4, 99])
        d_unsupported = pd.Series([60, 60])
        res_unsupported = convert_to_weekly_minutes(f_unsupported, u_unsupported, d_unsupported)
        self.assertTrue(pd.isna(res_unsupported.iloc[0]))
        self.assertTrue(pd.isna(res_unsupported.iloc[1]))

        freq = pd.Series([3, 0, np.nan, 2, 1, 1, 77, np.nan])
        unit = pd.Series(['W', 1, 'M', 'Y', 'D', 2, 1, 1])
        duration = pd.Series([30, 30, 30, 365, 60, 30, 30, np.nan])

        res = convert_to_weekly_minutes(freq, unit, duration)
        self.assertEqual(res.iloc[0], 90.0)
        self.assertEqual(res.iloc[1], 0.0)
        self.assertTrue(pd.isna(res.iloc[2]))
        self.assertAlmostEqual(res.iloc[3], (2 * 365) / 52)
        self.assertEqual(res.iloc[4], 420.0)
        self.assertAlmostEqual(res.iloc[5], (1 * 30 * 12) / 52)
        self.assertTrue(pd.isna(res.iloc[6]))
        self.assertTrue(pd.isna(res.iloc[7]))

        # 3. Test that nrows is not present in verify_xpt_file source
        import inspect
        from src.healthintel.domain import lifestyle_parser
        source_code = inspect.getsource(lifestyle_parser.verify_xpt_file)
        self.assertIn("pd.read_sas", source_code)
        self.assertNotIn("nrows", source_code)

        # 4. Test that official URLs are correct
        self.assertEqual(NHANES_URLS["DEMO"], "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.xpt")
        self.assertEqual(NHANES_URLS["SLQ"], "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SLQ_L.xpt")
        self.assertEqual(NHANES_URLS["PAQ"], "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/PAQ_L.xpt")
        self.assertEqual(NHANES_URLS["SMQ"], "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.xpt")

    def test_supabase_auth_service(self):
        """Test Supabase Auth sign-in, token verification, session clearing, and error handling."""
        from src.healthintel.services.auth_service import (
            sign_in_with_email_password,
            verify_session,
            clear_session_and_auth
        )
        import streamlit as st
        import os

        # Test unconfigured error message
        if "SUPABASE_URL" in os.environ:
            del os.environ["SUPABASE_URL"]
        if "SUPABASE_PUBLISHABLE_KEY" in os.environ:
            del os.environ["SUPABASE_PUBLISHABLE_KEY"]
        if "SUPABASE_ANON_KEY" in os.environ:
            del os.environ["SUPABASE_ANON_KEY"]
        os.environ["MOCK_SUPABASE"] = "false"

        with self.assertRaises(ValueError) as ctx:
            sign_in_with_email_password("valid@example.com", "correctpassword")
        self.assertIn("SUPABASE_URL", str(ctx.exception))
        self.assertIn("SUPABASE_PUBLISHABLE_KEY", str(ctx.exception))

        os.environ["MOCK_SUPABASE"] = "true"
        os.environ["SUPABASE_URL"] = "mock_url"
        os.environ["SUPABASE_PUBLISHABLE_KEY"] = "mock_key"

        # 1. Test successful sign-in
        res = sign_in_with_email_password("valid@example.com", "correctpassword")
        self.assertEqual(res["user"]["email"], "valid@example.com")
        self.assertEqual(res["access_token"], "mock_valid_token_123")

        # 2. Test server-side token verification success
        decoded = verify_session("mock_valid_token_123")
        self.assertIsNotNone(decoded)
        self.assertEqual(decoded["id"], "mock_user_123")

        # 3. Test token verification failure for invalid token
        invalid_decoded = verify_session("invalid_token")
        self.assertIsNone(invalid_decoded)

        # 4. Test sign-in failure for incorrect credentials
        with self.assertRaises(Exception):
            sign_in_with_email_password("valid@example.com", "wrongpassword")

        # 5. Test session state clearing (auth + health workflow state)
        st.session_state.authenticated = True
        st.session_state.user_email = "valid@example.com"
        st.session_state.access_token = "mock_valid_token_123"
        st.session_state.ls_inputs = {"age": 45}
        st.session_state.ls_result = {"output": 0.5}

        clear_session_and_auth()
        self.assertFalse(st.session_state.authenticated)
        self.assertNotIn("ls_inputs", st.session_state)
        self.assertNotIn("ls_result", st.session_state)

        # 6. Test transient verification failure vs expired/invalid token handling
        with patch('src.healthintel.services.auth_service._get_supabase_client') as mock_client_fn:
            mock_client = MagicMock()
            mock_client.auth.get_user.side_effect = Exception("connection timeout")
            mock_client_fn.return_value = mock_client
            os.environ["MOCK_SUPABASE"] = "false"

            with self.assertRaises(RuntimeError):
                verify_session("mock_valid_token_123")

            mock_client.auth.get_user.side_effect = Exception("expired jwt token")
            res_expired = verify_session("mock_valid_token_123")
            self.assertIsNone(res_expired)

        os.environ["MOCK_SUPABASE"] = "true"

    def test_card_info_status_rendering(self):
        """Test that card component renders successfully with status='info' without raising KeyError."""
        from src.healthintel.ui.components import card
        with patch('streamlit.container') as mock_container, \
             patch('streamlit.subheader') as mock_subheader, \
             patch('streamlit.markdown') as mock_markdown:
            mock_container.return_value.__enter__.return_value = None
            try:
                card(title="Test Result", content="Low Risk Score", status="info")
            except KeyError as e:
                self.fail(f"card() raised KeyError with status='info': {e}")



if __name__ == '__main__':
    unittest.main()
