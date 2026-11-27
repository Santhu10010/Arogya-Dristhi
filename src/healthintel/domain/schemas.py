"""
Arogya Dristhi Domain Schema Definitions.

Shared schema interfaces and validation for all domains.
Follows PRD and ARCHITECTURE.md requirements for separate module contracts.
"""
from typing import Dict, List, Optional, Any, TypedDict, Union
from enum import Enum
from datetime import datetime
import re


class DataType(str, Enum):
    """Supported data types for features."""
    INTEGER = "integer"
    NUMBER = "number"
    CATEGORY = "category"
    BOOLEAN = "boolean"


class FeatureValidationError(Exception):
    """Raised when feature validation fails."""
    pass


class FeatureDefinition(TypedDict):
    """Definition of a single feature."""
    feature_key: str
    display_label: str
    data_type: DataType
    unit: Optional[str]
    required: bool
    minimum_value: Optional[float]
    maximum_value: Optional[float]
    allowed_values: List[Any]
    description: str
    display_order: int


class ModuleSchema:
    """Schema for a module's features and validation rules."""

    def __init__(self, domain_key: str, features: List[FeatureDefinition],
                 schema_version: str = "1.0"):
        self.domain_key = domain_key
        self.features = features
        self.schema_version = schema_version
        self._feature_map = {f["feature_key"]: f for f in features}
        self._validate_features()

    def _validate_features(self):
        """Validate feature definitions."""
        seen_keys = set()
        for feature in self.features:
            if feature["feature_key"] in seen_keys:
                raise ValueError(f"Duplicate feature_key: {feature['feature_key']}")
            seen_keys.add(feature["feature_key"])

            try:
                DataType(feature["data_type"])
            except ValueError:
                raise ValueError(f"Invalid data_type for {feature['feature_key']}: {feature['data_type']}")

            if feature["data_type"] in [DataType.INTEGER, DataType.NUMBER]:
                min_val = feature.get("minimum_value")
                max_val = feature.get("maximum_value")
                if min_val is not None and max_val is not None and min_val > max_val:
                    raise ValueError(f"minimum_value > maximum_value for {feature['feature_key']}")

            if feature.get("display_order", 0) < 0:
                raise ValueError(f"display_order must be >= 0 for {feature['feature_key']}")

    def get_feature(self, feature_key: str) -> Optional[FeatureDefinition]:
        """Get feature definition by key."""
        return self._feature_map.get(feature_key)

    def get_feature_keys(self) -> List[str]:
        """Get list of all feature keys."""
        return list(self._feature_map.keys())

    def get_required_features(self) -> List[FeatureDefinition]:
        """Get all required features."""
        return [f for f in self.features if f["required"]]

    def get_optional_features(self) -> List[FeatureDefinition]:
        """Get all optional features."""
        return [f for f in self.features if not f["required"]]

    def validate_value(self, feature_key: str, value: Any) -> List[str]:
        """
        Validate a value against feature definition.
        Returns list of error messages, empty list if valid.
        """
        feature = self.get_feature(feature_key)
        if not feature:
            return [f"Unknown feature: {feature_key}"]

        errors = []

        if feature["required"] and value is None:
            errors.append(f"{feature['display_label']} is required")
            return errors

        if value is None:
            return []

        data_type = DataType(feature["data_type"])

        if data_type == DataType.INTEGER:
            if not isinstance(value, int):
                try:
                    value = int(value)
                except (ValueError, TypeError):
                    errors.append(f"{feature['display_label']} must be an integer")
                    return errors

            min_val = feature.get("minimum_value")
            max_val = feature.get("maximum_value")
            if min_val is not None and value < min_val:
                errors.append(f"{feature['display_label']} must be at least {min_val}")
            if max_val is not None and value > max_val:
                errors.append(f"{feature['display_label']} must be at most {max_val}")

        elif data_type == DataType.NUMBER:
            if not isinstance(value, (int, float)):
                try:
                    value = float(value)
                except (ValueError, TypeError):
                    errors.append(f"{feature['display_label']} must be a number")
                    return errors

            min_val = feature.get("minimum_value")
            max_val = feature.get("maximum_value")
            if min_val is not None and value < min_val:
                errors.append(f"{feature['display_label']} must be at least {min_val}")
            if max_val is not None and value > max_val:
                errors.append(f"{feature['display_label']} must be at most {max_val}")

        elif data_type == DataType.CATEGORY:
            allowed = feature.get("allowed_values", [])
            if allowed and value not in allowed:
                allowed_str = ", ".join(str(v) for v in allowed[:5])
                if len(allowed) > 5:
                    allowed_str += f" (and {len(allowed) - 5} more)"
                errors.append(f"{feature['display_label']} must be one of: {allowed_str}")

        elif data_type == DataType.BOOLEAN:
            if not isinstance(value, bool):
                if isinstance(value, str):
                    if value.lower() not in ["true", "false", "yes", "no", "1", "0"]:
                        errors.append(f"{feature['display_label']} must be true or false")
                else:
                    errors.append(f"{feature['display_label']} must be true or false")

        return errors

    def validate_inputs(self, inputs: Dict[str, Any]) -> Dict[str, List[str]]:
        """Validate all inputs against schema."""
        errors = {}

        for feature in self.get_required_features():
            val = inputs.get(feature["feature_key"])
            if feature["feature_key"] not in inputs or val is None or (isinstance(val, str) and val.strip() == ""):
                errors[feature["feature_key"]] = [f"{feature['display_label']} is required"]

        for feature_key, value in inputs.items():
            feature_errors = self.validate_value(feature_key, value)
            if feature_errors:
                errors[feature_key] = feature_errors

        return errors

    def get_sorted_features(self) -> List[FeatureDefinition]:
        """Get features sorted by display_order, then by feature_key."""
        return sorted(self.features,
                     key=lambda f: (f.get("display_order", 0), f["feature_key"]))

    def to_dict(self) -> Dict[str, Any]:
        """Convert schema to dictionary."""
        return {
            "domain_key": self.domain_key,
            "schema_version": self.schema_version,
            "features": self.features,
            "feature_count": len(self.features),
            "required_count": len(self.get_required_features()),
            "optional_count": len(self.get_optional_features()),
        }


def create_schema_from_manifest(manifest: Dict[str, Any]) -> ModuleSchema:
    """Create ModuleSchema from module manifest."""
    module_sec = manifest.get("module") or {}
    domain_key = module_sec.get("domain_key")
    if not domain_key:
        raise ValueError("Missing domain_key in module manifest.")
    if domain_key not in ["cardiovascular", "diabetes", "lifestyle"]:
        raise ValueError(f"Unknown or unsupported domain key: {domain_key}")

    features_config = manifest.get("features", {})
    schema_version = features_config.get("schema_version", "1.0")
    features = features_config.get("items", [])

    if not features:
        if domain_key == "diabetes":
            from src.healthintel.domain.diabetes import DIABETES_FEATURES
            features = DIABETES_FEATURES
        elif domain_key == "cardiovascular":
            from src.healthintel.domain.cardiovascular import CARDIOVASCULAR_FEATURES
            features = CARDIOVASCULAR_FEATURES
        elif domain_key == "lifestyle":
            from src.healthintel.domain.lifestyle import LIFESTYLE_FEATURES
            features = LIFESTYLE_FEATURES

    for feature in features:
        if "data_type" in feature:
            try:
                DataType(feature["data_type"])
            except ValueError:
                feature["data_type"] = DataType.CATEGORY.value

    if domain_key == "diabetes" and schema_version == "1.0":
        from src.healthintel.domain.diabetes import DiabetesModuleSchema
        return DiabetesModuleSchema(domain_key, features, schema_version)
    elif domain_key == "lifestyle":
        from src.healthintel.domain.lifestyle import LifestyleModuleSchema
        return LifestyleModuleSchema(domain_key, features, schema_version)

    return ModuleSchema(domain_key, features, schema_version)
