"""
Local Report Parser Service.

Parses documented structured report formats (CSV or JSON lab reports) locally,
validating fields against domain feature schemas without storing or logging raw data.
Following PRD section 6.3 and PLAN.md Phase 5 (R1-R5).
"""
import json
import csv
import math
io_mod = None
from pathlib import Path
from typing import Dict, Any, Tuple, Optional, List
import io

from src.healthintel.domain.schemas import create_schema_from_manifest
from src.healthintel.services.model_registry import registry
from config.settings import settings


class ReportParserService:
    """Parses structured lab reports locally for explicit user review and confirmation."""

    @staticmethod
    def parse_uploaded_file(file_bytes: bytes, file_name: str, domain_key: str) -> Tuple[Dict[str, Any], List[str]]:
        """
        Parse uploaded file bytes (CSV or JSON) for a specific domain using exact documented structure.
        Enforces strict schema matching: rejecting reordered/extra headers, extra cells/missing cells in CSV,
        duplicate JSON/CSV keys, unknown feature keys, decimal values for integers, non-finite numbers (NaN/Infinity),
        and returning no candidates if any error occurs.
        Returns extracted candidate values and sanitized warning/error messages.
        Does not persist or log file contents or personal health information.
        """
        candidates: Dict[str, Any] = {}
        errors: List[str] = []

        if domain_key not in ["cardiovascular", "diabetes"]:
            raise ValueError(f"Unknown or unsupported domain key: {domain_key}")

        if not file_bytes:
            return {}, ["Uploaded file is empty."]

        if len(file_bytes) > settings.max_upload_bytes:
            return {}, [f"Uploaded file exceeds maximum allowed size of {settings.max_upload_mb} MB."]

        file_lower = file_name.lower()
        if not (file_lower.endswith(".csv") or file_lower.endswith(".json")):
            return {}, ["Unsupported file format. Please upload a structured CSV or JSON report."]

        module = registry.get_module(domain_key)
        if not module:
            raise ValueError(f"Unknown or unsupported domain key: {domain_key}")
        # Resolve the live manifest so parser validation follows the active
        # artifact schema after a model replacement.
        schema = create_schema_from_manifest(module.manifest)
        valid_feature_keys = schema.get_feature_keys()

        def validate_and_convert(feat_key: str, val: Any, feature_def: Dict[str, Any]) -> Tuple[bool, Any, Optional[str]]:
            # Check non-finite numeric values (NaN, Infinity, -Infinity)
            if isinstance(val, (int, float)):
                if math.isnan(val) or math.isinf(val):
                    return False, None, "Non-finite numeric value (NaN/Infinity) is not allowed."
            elif isinstance(val, str):
                v_lower = val.strip().lower()
                if v_lower in ["nan", "inf", "-inf", "infinity", "-infinity"]:
                    return False, None, "Non-finite numeric value (NaN/Infinity) is not allowed."

            dtype = feature_def["data_type"]
            if dtype == "integer":
                if isinstance(val, float):
                    if not val.is_integer():
                        return False, None, f"Decimal value supplied for integer feature '{feat_key}'."
                    return True, int(val), None
                elif isinstance(val, (int, str)):
                    try:
                        f = float(str(val).strip())
                        if math.isnan(f) or math.isinf(f):
                            return False, None, "Non-finite numeric value."
                        if not f.is_integer():
                            return False, None, f"Decimal value supplied for integer feature '{feat_key}'."
                        return True, int(f), None
                    except (ValueError, TypeError):
                        return False, None, f"Could not parse value for feature '{feat_key}'."
                else:
                    return False, None, f"Could not parse value for feature '{feat_key}'."

            elif dtype == "number":
                if isinstance(val, str):
                    try:
                        f = float(val.strip())
                        if math.isnan(f) or math.isinf(f):
                            return False, None, "Non-finite numeric value."
                        return True, f, None
                    except (ValueError, TypeError):
                        return False, None, f"Could not parse value for feature '{feat_key}'."
                elif isinstance(val, (int, float)):
                    if math.isnan(val) or math.isinf(val):
                        return False, None, "Non-finite numeric value."
                    return True, float(val), None
                else:
                    return False, None, f"Could not parse value for feature '{feat_key}'."

            elif dtype == "category":
                try:
                    if isinstance(val, (int, float)):
                        if math.isnan(val) or math.isinf(val):
                            return False, None, "Non-finite numeric value."
                        if isinstance(val, float) and val.is_integer():
                            return True, int(val), None
                        return True, val, None
                    elif isinstance(val, str):
                        v_str = val.strip()
                        if v_str.isdigit():
                            return True, int(v_str), None
                        elif "." in v_str:
                            try:
                                f = float(v_str)
                                if math.isnan(f) or math.isinf(f):
                                    return False, None, "Non-finite numeric value."
                                if f.is_integer():
                                    return True, int(f), None
                                return True, f, None
                            except ValueError:
                                return True, v_str, None
                        return True, v_str, None
                    else:
                        return True, val, None
                except Exception:
                    return True, val, None
            else:
                return True, val, None

        try:
            if file_lower.endswith(".json"):
                text_content = file_bytes.decode("utf-8", errors="ignore")

                def object_pairs_hook(pairs):
                    d = {}
                    for k, v in pairs:
                        if k in d:
                            raise ValueError(f"Duplicate key '{k}' in JSON report.")
                        d[k] = v
                    return d

                try:
                    data = json.loads(text_content, object_pairs_hook=object_pairs_hook)
                except Exception:
                    return {}, ["Invalid JSON structure or duplicate keys detected."]

                if isinstance(data, dict):
                    extra_top_keys = [k for k in data.keys() if k != "features"]
                    if extra_top_keys:
                        return {}, ["Invalid JSON structure. Extra top-level keys detected. Expected only 'features'."]

                    features_dict = data.get("features")
                    if not isinstance(features_dict, dict):
                        return {}, ["Invalid JSON structure. Expected exact supported format with 'features' root object."]

                    for k, v in features_dict.items():
                        if k not in valid_feature_keys:
                            errors.append(f"Unknown feature key '{k}' in report.")
                            continue

                        feature_def = schema.get_feature(k)
                        if feature_def:
                            success, parsed_val, err_msg = validate_and_convert(k, v, feature_def)
                            if success:
                                # Also validate against schema validation (e.g. diabetes zero checks)
                                schema_errs = schema.validate_value(k, parsed_val)
                                if schema_errs:
                                    errors.extend(schema_errs)
                                else:
                                    candidates[k] = parsed_val
                            else:
                                errors.append(err_msg or f"Could not parse value for feature '{k}'.")
                else:
                    return {}, ["Invalid JSON structure. Expected dictionary object."]

            elif file_lower.endswith(".csv"):
                text_content = file_bytes.decode("utf-8", errors="ignore")
                f_io = io.StringIO(text_content)
                raw_reader = csv.reader(f_io)

                header = next(raw_reader, None)
                if header != ["feature_key", "value"]:
                    return {}, ["Unsupported CSV structure. Expected exact columns: feature_key,value in exact order with no extra columns."]

                seen_keys = set()
                row_count = 0
                for row_cells in raw_reader:
                    row_count += 1
                    # Reject malformed rows with extra cells or missing cells (blank values not allowed)
                    if len(row_cells) != 2:
                        return {}, ["Malformed CSV row: expected exactly 2 cells (feature_key, value)."]

                    feat_key = row_cells[0]
                    val_str = row_cells[1]

                    if not feat_key or not feat_key.strip() or not val_str or not val_str.strip():
                        return {}, ["Malformed CSV row: missing feature key or value."]

                    feat_key = feat_key.strip()
                    val_str = val_str.strip()

                    if feat_key in seen_keys:
                        errors.append(f"Duplicate feature key '{feat_key}' in report.")
                        continue
                    seen_keys.add(feat_key)

                    if feat_key not in valid_feature_keys:
                        errors.append(f"Unknown feature key '{feat_key}' in report.")
                        continue

                    feature_def = schema.get_feature(feat_key)
                    if feature_def:
                        success, parsed_val, err_msg = validate_and_convert(feat_key, val_str, feature_def)
                        if success:
                            schema_errs = schema.validate_value(feat_key, parsed_val)
                            if schema_errs:
                                errors.extend(schema_errs)
                            else:
                                candidates[feat_key] = parsed_val
                        else:
                            errors.append(err_msg or f"Could not parse value for feature '{feat_key}'.")

                if row_count == 0:
                    return {}, ["CSV file is empty or missing data rows."]
            else:
                return {}, ["Unsupported file format."]

        except Exception:
            return {}, ["Error parsing report due to malformed input."]

        # If any unknown or duplicate feature key or parsing error occurred, reject the whole file and return no candidates
        if errors:
            return {}, errors

        return candidates, errors


report_parser_service = ReportParserService()
