"""
Arogya Dristhi Model Registry Service.

Loads module manifests, resolves model availability, and provides module status.
Follows ARCHITECTURE.md and PLAN.md D1/D4 requirements.
"""
import os
import yaml
import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional, Any, TypedDict
from datetime import datetime

from config.settings import settings


class ModuleFeature(TypedDict):
    """Feature definition from module manifest."""
    feature_key: str
    display_label: str
    data_type: str  # integer, number, category, boolean
    unit: Optional[str]
    required: bool
    minimum_value: Optional[float]
    maximum_value: Optional[float]
    allowed_values: List[Any]
    description: str
    display_order: int


class ModuleTarget(TypedDict):
    """Target definition from module manifest."""
    name: Optional[str]
    definition: Optional[str]
    positive_class: Optional[str]
    eligible_population: Optional[str]
    intended_use: str


class ModuleStatus:
    """Represents a module's status and availability."""

    def __init__(self, domain_key: str, manifest: Dict[str, Any]):
        self.domain_key = domain_key
        self.manifest = manifest
        self._validate_manifest()

    def _validate_manifest(self):
        """Validate manifest structure and required fields."""
        required_sections = ["module", "target", "dataset", "features",
                           "model", "release", "limitations", "ui"]
        for section in required_sections:
            if section not in self.manifest:
                raise ValueError(f"Manifest for {self.domain_key} missing section: {section}")

        # Module section validation
        module = self.manifest["module"]
        if module.get("domain_key") != self.domain_key:
            raise ValueError(f"Manifest domain_key mismatch: expected {self.domain_key}, got {module.get('domain_key')}")

        valid_statuses = {"in_progress", "active", "archived"}
        if module.get("status") not in valid_statuses:
            raise ValueError(f"Invalid module status: {module.get('status')}")

    @property
    def display_name(self) -> str:
        return self.manifest["module"]["display_name"]

    @property
    def status(self) -> str:
        return self.manifest["module"]["status"]

    @property
    def target(self) -> ModuleTarget:
        return self.manifest["target"]

    @property
    def model_version(self) -> Optional[str]:
        return self.manifest["model"]["version"]

    @property
    def model_status(self) -> str:
        return self.manifest["model"]["status"]

    @property
    def release_decision(self) -> str:
        return self.manifest["release"]["latest_review_decision"]

    @property
    def is_published(self) -> bool:
        """Check if model is published and available for prediction."""
        # Model must be published
        if self.model_status != "published":
            return False

        # Release must be approved
        if self.release_decision != "approved":
            return False

        # For lifestyle, evidence gate must be passed
        if self.domain_key == "lifestyle":
            evidence_gate = self.manifest.get("evidence_gate", {})
            if evidence_gate.get("active", True):
                return False

        return True

    @property
    def is_available(self) -> bool:
        """Check if module is available for prediction (published, artifact exists, and checksum matches)."""
        demo_candidate = (
            self.domain_key == "diabetes"
            and self.model_status == "in_progress"
            and self.release_decision == "in_review"
            and self.manifest["release"].get("academic_demo_enabled") is True
        )
        if not self.is_published and not demo_candidate:
            return False

        # Check if artifact exists and is valid
        artifact_uri = self.manifest["model"].get("artifact_uri")
        artifact_sha256 = self.manifest["model"].get("artifact_sha256")

        if not artifact_uri or not artifact_sha256:
            return False

        # Verify artifact exists and checksum matches
        artifact_path = settings.model_dir / artifact_uri
        if not artifact_path.exists():
            return False

        try:
            with open(artifact_path, 'rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()
                return file_hash == artifact_sha256
        except (IOError, OSError):
            return False

    @property
    def features(self) -> List[ModuleFeature]:
        """Get feature schema for this module."""
        features_config = self.manifest["features"]
        return features_config.get("items", [])

    @property
    def schema_version(self) -> str:
        """Get feature schema version."""
        return self.manifest["features"].get("schema_version", "1.0")

    @property
    def limitations(self) -> List[str]:
        """Get module limitations."""
        return self.manifest["limitations"]

    @property
    def ui_config(self) -> Dict[str, Any]:
        """Get UI configuration."""
        return self.manifest["ui"]

    @property
    def evidence_checklist(self) -> Dict[str, bool]:
        """Get evidence checklist."""
        return self.manifest["release"].get("evidence_checklist", {})

    def get_checklist_completion(self) -> float:
        """Calculate evidence checklist completion percentage."""
        checklist = self.evidence_checklist
        if not checklist:
            return 0.0

        completed = sum(1 for item in checklist.values() if item)
        total = len(checklist)
        return (completed / total) * 100 if total > 0 else 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "domain_key": self.domain_key,
            "display_name": self.display_name,
            "status": self.status,
            "model_version": self.model_version,
            "model_status": self.model_status,
            "is_published": self.is_published,
            "is_available": self.is_available,
            "release_decision": self.release_decision,
            "target": self.target,
            "schema_version": self.schema_version,
            "feature_count": len(self.features),
            "checklist_completion": self.get_checklist_completion(),
            "limitations": self.limitations[:3],  # First 3 limitations
            "ui_config": self.ui_config,
        }


class ModelRegistry:
    """Registry for loading and managing module manifests."""

    def __init__(self):
        self.modules: Dict[str, ModuleStatus] = {}
        self._load_modules()

    def _load_modules(self):
        """Load all module manifests from config directory."""
        module_dir = settings.module_config_dir
        if not module_dir.exists():
            raise FileNotFoundError(f"Module config directory not found: {module_dir}")

        expected_modules = ["cardiovascular", "diabetes", "lifestyle"]
        for domain_key in expected_modules:
            manifest_path = module_dir / f"{domain_key}.yaml"
            if not manifest_path.exists():
                raise FileNotFoundError(f"Manifest not found for {domain_key}: {manifest_path}")

            try:
                with open(manifest_path, 'r', encoding='utf-8') as f:
                    manifest = yaml.safe_load(f)
                    self.modules[domain_key] = ModuleStatus(domain_key, manifest)
            except yaml.YAMLError as e:
                raise ValueError(f"Failed to parse manifest for {domain_key}: {e}")
            except Exception as e:
                raise ValueError(f"Failed to load manifest for {domain_key}: {e}")

    def get_module(self, domain_key: str) -> Optional[ModuleStatus]:
        """Get module by domain key."""
        return self.modules.get(domain_key)

    def get_all_modules(self) -> List[ModuleStatus]:
        """Get all modules."""
        return list(self.modules.values())

    def get_available_modules(self) -> List[ModuleStatus]:
        """Get modules available for prediction."""
        return [module for module in self.modules.values() if module.is_available]

    def get_in_progress_modules(self) -> List[ModuleStatus]:
        """Get modules that are in progress (not archived)."""
        return [module for module in self.modules.values()
                if module.status == "in_progress"]

    def validate_artifact(self, domain_key: str) -> bool:
        """Validate artifact existence and checksum for a module."""
        module = self.get_module(domain_key)
        if not module or not module.is_published:
            return False

        artifact_uri = module.manifest["model"].get("artifact_uri")
        artifact_sha256 = module.manifest["model"].get("artifact_sha256")

        if not artifact_uri or not artifact_sha256:
            return False

        artifact_path = settings.model_dir / artifact_uri
        if not artifact_path.exists():
            return False

        # Verify SHA-256 checksum
        try:
            with open(artifact_path, 'rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()
                return file_hash == artifact_sha256
        except (IOError, OSError):
            return False

    def get_module_summary(self, domain_key: str) -> Dict[str, Any]:
        """Get summary for UI display."""
        module = self.get_module(domain_key)
        if not module:
            return {
                "domain_key": domain_key,
                "display_name": domain_key.title(),
                "status": "unknown",
                "is_available": False,
                "unavailable_reason": "Module not found in registry"
            }

        summary = module.to_dict()

        # Add availability reason
        if module.is_available:
            summary["availability"] = "available"
            summary["availability_reason"] = "Model is published and artifact verified"
        else:
            summary["availability"] = "unavailable"
            if module.domain_key == "lifestyle" and module.manifest.get("evidence_gate", {}).get("active", False):
                summary["availability_reason"] = module.manifest["evidence_gate"].get("blocking_reason",
                    "Lifestyle evidence gate not passed")
            elif module.model_status != "published":
                summary["availability_reason"] = f"Model status: {module.model_status}"
            elif module.release_decision != "approved":
                summary["availability_reason"] = f"Release decision: {module.release_decision}"
            else:
                summary["availability_reason"] = "Missing artifact or checksum validation failed"

        return summary

    def get_home_page_data(self) -> Dict[str, Any]:
        """Get data for home page display."""
        modules_data = {}
        for domain_key in ["cardiovascular", "diabetes", "lifestyle"]:
            module = self.get_module(domain_key)
            if module:
                modules_data[domain_key] = {
                    "display_name": module.display_name,
                    "status": module.status,
                    "model_version": module.model_version,
                    "is_available": module.is_available,
                    "card_description": module.ui_config.get("card_description", ""),
                    "action_label": module.ui_config.get("action_label", "Learn more"),
                    "badge_text": self._get_badge_text(module),
                    "badge_variant": self._get_badge_variant(module),
                }
            else:
                # Fallback if module not loaded
                modules_data[domain_key] = {
                    "display_name": domain_key.title(),
                    "status": "in_progress",
                    "model_version": None,
                    "is_available": False,
                    "card_description": f"{domain_key.title()} module; target and dataset must be documented before release.",
                    "action_label": "Learn more",
                    "badge_text": "In progress",
                    "badge_variant": "warning",
                }

        return modules_data

    def _get_badge_text(self, module: ModuleStatus) -> str:
        """Get appropriate badge text for module status."""
        if module.domain_key == "lifestyle":
            evidence_gate = module.manifest.get("evidence_gate", {})
            if evidence_gate.get("active", False):
                return "Research definition in progress"
        return module.status.replace("_", " ").title()

    def _get_badge_variant(self, module: ModuleStatus) -> str:
        """Get badge variant based on module status."""
        if module.is_available:
            return "success"
        elif module.status == "in_progress" or module.domain_key == "lifestyle":
            return "warning"
        elif module.status == "archived":
            return "neutral"
        else:
            return "warning"

    def reload(self):
        """Reload all module manifests."""
        self.modules.clear()
        self._load_modules()


# Global registry instance
try:
    registry = ModelRegistry()
except Exception as e:
    # Create a minimal registry for error recovery
    print(f"Warning: Failed to load model registry: {e}")
    registry = None
