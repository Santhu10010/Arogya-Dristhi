"""
Unit tests for Arogya Dristhi UI components and model registry.
Runs with Python standard library.
"""
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from pathlib import Path

# Add root directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

class TestUIComponentsAndRegistry(unittest.TestCase):

    def test_badge_rendering(self):
        """Test badge function returns valid HTML string with inline styles."""
        # Mock streamlit and theme
        with patch('src.healthintel.ui.components.st') as mock_st, \
             patch('src.healthintel.ui.components.theme') as mock_theme:

            mock_theme.colors = {
                "success": "#10B981",
                "warning": "#F59E0B",
                "error": "#EF4444",
                "secondary": "#E5E7EB",
                "background": "#FFFFFF",
                "text": "#1F2937"
            }
            mock_theme.shape = {"border_radius_pill": 9999}
            mock_theme.typography = {
                "small": {"size": "12px", "weight": "500", "line_height": "16px"}
            }
            mock_theme.get_spacing.return_value = "8px"

            from src.healthintel.ui.components import badge

            b_html = badge("Active", variant="success")
            self.assertIn("Active", b_html)
            self.assertIn("span", b_html)
            self.assertIn("background-color: #10B981", b_html)
            self.assertIn("border-radius: 9999px", b_html)

    def test_model_registry_loading(self):
        """Test model registry loads manifests successfully."""
        from src.healthintel.services.model_registry import ModelRegistry
        try:
            reg = ModelRegistry()
            modules = reg.get_all_modules()
            self.assertGreaterEqual(len(modules), 3)

            cv = reg.get_module("cardiovascular")
            self.assertIsNotNone(cv)
            self.assertEqual(cv.domain_key, "cardiovascular")
        except Exception as e:
            self.fail(f"ModelRegistry failed to load manifests: {e}")

    def test_lifestyle_page_reads_dataset_from_manifest(self):
        """The gated Lifestyle page must use ModuleStatus.manifest, not a missing dataset attribute."""
        page_path = Path(__file__).resolve().parents[1] / 'pages' / '4_Lifestyle.py'
        source = page_path.read_text(encoding='utf-8')
        self.assertIn("module.manifest.get('dataset'", source)
        self.assertNotIn("module.dataset", source)

if __name__ == '__main__':
    unittest.main()
