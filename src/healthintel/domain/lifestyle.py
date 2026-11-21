"""
Lifestyle Domain Schema & Adapter.

Defines feature definitions, schema validation, and domain service for the lifestyle module.
"""
from typing import Dict, List, Any
from src.healthintel.domain.schemas import ModuleSchema, FeatureDefinition, DataType


LIFESTYLE_FEATURES: List[FeatureDefinition] = [
    {
        "feature_key": "age",
        "display_label": "Age",
        "data_type": DataType.INTEGER,
        "unit": "years",
        "required": True,
        "minimum_value": 18,
        "maximum_value": 80,
        "allowed_values": [],
        "description": "Age in years (adult cohort >= 18).",
        "display_order": 1,
    },
    {
        "feature_key": "sex",
        "display_label": "Biological Sex",
        "data_type": DataType.CATEGORY,
        "unit": None,
        "required": True,
        "minimum_value": None,
        "maximum_value": None,
        "allowed_values": [0, 1],
        "description": "Biological sex (0 = female, 1 = male).",
        "display_order": 2,
    },
    {
        "feature_key": "moderate_activity_minutes_week",
        "display_label": "Moderate Leisure Activity",
        "data_type": DataType.INTEGER,
        "unit": "minutes/week",
        "required": True,
        "minimum_value": 0,
        "maximum_value": 2000,
        "allowed_values": [],
        "description": "Moderate leisure physical activity minutes per week.",
        "display_order": 3,
    },
    {
        "feature_key": "vigorous_activity_minutes_week",
        "display_label": "Vigorous Leisure Activity",
        "data_type": DataType.INTEGER,
        "unit": "minutes/week",
        "required": True,
        "minimum_value": 0,
        "maximum_value": 2000,
        "allowed_values": [],
        "description": "Vigorous leisure physical activity minutes per week.",
        "display_order": 4,
    },
    {
        "feature_key": "sedentary_minutes_day",
        "display_label": "Sedentary Time",
        "data_type": DataType.INTEGER,
        "unit": "minutes/day",
        "required": True,
        "minimum_value": 0,
        "maximum_value": 1440,
        "allowed_values": [],
        "description": "Total minutes spent sitting or reclining per day.",
        "display_order": 5,
    },
    {
        "feature_key": "current_smoker",
        "display_label": "Current Smoking Status",
        "data_type": DataType.CATEGORY,
        "unit": None,
        "required": True,
        "minimum_value": None,
        "maximum_value": None,
        "allowed_values": [0, 1],
        "description": "Current cigarette smoking status (0 = non-smoker, 1 = current smoker).",
        "display_order": 6,
    },
]


class LifestyleModuleSchema(ModuleSchema):
    """Custom ModuleSchema for Lifestyle domain."""
    pass


lifestyle_schema = LifestyleModuleSchema("lifestyle", LIFESTYLE_FEATURES, schema_version="1.0")
