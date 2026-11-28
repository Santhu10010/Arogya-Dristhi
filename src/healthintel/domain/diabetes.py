"""
Diabetes Domain Adapter & Schema.

Defines the supported feature schema, validation rules, and input guidance
for the diabetes module, including mandatory population disclosures.
"""
from typing import Dict, List, Any
from src.healthintel.domain.schemas import ModuleSchema, FeatureDefinition, DataType


DIABETES_FEATURES: List[FeatureDefinition] = [
    {
        "feature_key": "pregnancies",
        "display_label": "Number of Pregnancies",
        "data_type": DataType.INTEGER,
        "unit": "count",
        "required": True,
        "minimum_value": 0,
        "maximum_value": 20,
        "allowed_values": [],
        "description": "Number of times pregnant.",
        "display_order": 1,
    },
    {
        "feature_key": "glucose",
        "display_label": "Plasma Glucose Concentration",
        "data_type": DataType.INTEGER,
        "unit": "mg/dl",
        "required": True,
        "minimum_value": 0,
        "maximum_value": 199,
        "allowed_values": [],
        "description": "Plasma glucose concentration at the nondiabetic index examination, measured 2 hours after an oral glucose tolerance test.",
        "display_order": 2,
    },
    {
        "feature_key": "blood_pressure",
        "display_label": "Diastolic Blood Pressure",
        "data_type": DataType.INTEGER,
        "unit": "mmHg",
        "required": True,
        "minimum_value": 0,
        "maximum_value": 150,
        "allowed_values": [],
        "description": "Diastolic blood pressure in mmHg.",
        "display_order": 3,
    },
    {
        "feature_key": "skin_thickness",
        "display_label": "Triceps Skin Fold Thickness",
        "data_type": DataType.INTEGER,
        "unit": "mm",
        "required": True,
        "minimum_value": 0,
        "maximum_value": 100,
        "allowed_values": [],
        "description": "Triceps skin fold thickness in mm.",
        "display_order": 4,
    },
    {
        "feature_key": "insulin",
        "display_label": "2-Hour Serum Insulin",
        "data_type": DataType.INTEGER,
        "unit": "mu U/ml",
        "required": True,
        "minimum_value": 0,
        "maximum_value": 900,
        "allowed_values": [],
        "description": "2-Hour serum insulin in mu U/ml.",
        "display_order": 5,
    },
    {
        "feature_key": "bmi",
        "display_label": "Body Mass Index (BMI)",
        "data_type": DataType.NUMBER,
        "unit": "kg/m²",
        "required": True,
        "minimum_value": 0.0,
        "maximum_value": 70.0,
        "allowed_values": [],
        "description": "Body mass index (weight in kg / height in m²).",
        "display_order": 6,
    },
    {
        "feature_key": "diabetes_pedigree",
        "display_label": "Diabetes Pedigree Function",
        "data_type": DataType.NUMBER,
        "unit": "",
        "required": True,
        "minimum_value": 0.0,
        "maximum_value": 3.0,
        "allowed_values": [],
        "description": "Diabetes pedigree function (scoring genetic family history of diabetes).",
        "display_order": 7,
    },
    {
        "feature_key": "age",
        "display_label": "Age",
        "data_type": DataType.INTEGER,
        "unit": "years",
        "required": True,
        "minimum_value": 21,
        "maximum_value": 81,
        "allowed_values": [],
        "description": "Age in years.",
        "display_order": 8,
    },
]

class DiabetesModuleSchema(ModuleSchema):
    """Custom ModuleSchema for Diabetes enforcing zero-rejection policy for physiological metrics."""
    def validate_value(self, feature_key: str, value: Any) -> List[str]:
        # Reject zero for features where zero indicates missing/invalid physiologically (glucose, blood_pressure, skin_thickness, insulin, bmi)
        if feature_key in ["glucose", "blood_pressure", "skin_thickness", "insulin", "bmi"]:
            if value is not None:
                try:
                    f_val = float(value)
                    if f_val == 0.0:
                        feature = self.get_feature(feature_key)
                        label = feature["display_label"] if feature else feature_key
                        return [f"{label} cannot be zero (zero indicates missing/invalid value). Please enter a valid measurement or leave blank if unsupported."]
                except (ValueError, TypeError):
                    pass
        return super().validate_value(feature_key, value)


diabetes_schema = DiabetesModuleSchema("diabetes", DIABETES_FEATURES, schema_version="1.0")
