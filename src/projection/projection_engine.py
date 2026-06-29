import re
import logging
from typing import List, Dict, Any, Optional
from ..models.canonical import Candidate

logger = logging.getLogger(__name__)

class ProjectionEngine:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.fields_config = config.get("fields", [])
        self.include_confidence = config.get("include_confidence", True)
        self.on_missing = config.get("on_missing", "null")

    def project(self, candidate: Candidate) -> Dict[str, Any]:
        # maps a single Candidate model to configured schema format
        candidate_dict = candidate.model_dump(mode="json")
        projected = {}

        for field_cfg in self.fields_config:
            path = field_cfg.get("path")
            from_path = field_cfg.get("from")
            field_type = field_cfg.get("type")
            required = field_cfg.get("required", False)
            normalize = field_cfg.get("normalize")

            output_key = path
            source_path = from_path if from_path else path

            value = self._get_by_path(candidate_dict, source_path)

            if normalize and value is not None:
                if normalize == "E164":
                    from ..normalization.phone import normalize_phone
                    if isinstance(value, list):
                        value = [normalize_phone(v) for v in value if v]
                        value = [v for v in value if v]
                    else:
                        value = normalize_phone(value)
                elif normalize == "canonical":
                    from ..normalization.skill import normalize_skill
                    if isinstance(value, list):
                        value = [normalize_skill(v) for v in value if v]
                        value = [v for v in value if v]
                    else:
                        value = normalize_skill(value)

            if value is None or (isinstance(value, list) and len(value) == 0 and field_type not in ["array", "string[]"]):
                if required:
                    raise ValueError(f"Required field '{output_key}' (source: '{source_path}') is missing or empty.")
                
                if self.on_missing == "omit":
                    continue
                else:
                    projected[output_key] = None
            else:
                coerced_value = self._coerce_type(value, field_type)
                projected[output_key] = coerced_value

        if self.include_confidence and "overall_confidence" in candidate_dict:
            projected["overall_confidence"] = candidate_dict["overall_confidence"]

        if self.config.get("include_provenance", True) and "provenance" in candidate_dict:
            projected["provenance"] = candidate_dict["provenance"]

        return projected

    def _get_by_path(self, data: Any, path: str) -> Any:
        # dot-notated lookup with list index/mapping handling
        parts = path.split(".")
        current = data

        for part in parts:
            if current is None:
                return None

            part_clean = part.replace("[]", "")
            array_match = re.match(r"^(\w+)\[(\d+)\]$", part_clean)
            if array_match:
                field = array_match.group(1)
                idx = int(array_match.group(2))
                
                if isinstance(current, dict):
                    current = current.get(field)
                else:
                    return None

                if isinstance(current, list) and idx < len(current):
                    current = current[idx]
                else:
                    return None
            else:
                if isinstance(current, list):
                    current = [
                        item.get(part_clean) 
                        for item in current 
                        if isinstance(item, dict) and part_clean in item
                    ]
                elif isinstance(current, dict):
                    current = current.get(part_clean)
                else:
                    return None

        return current

    def _coerce_type(self, value: Any, field_type: Optional[str]) -> Any:
        # standard type castings
        if field_type is None:
            return value

        if field_type == "string":
            if isinstance(value, list):
                return ", ".join(str(v) for v in value)
            return str(value)
        elif field_type == "number":
            try:
                return float(value) if "." in str(value) else int(value)
            except (ValueError, TypeError):
                return value
        elif field_type in ["array", "string[]"]:
            if isinstance(value, list):
                return value
            return [value]
        elif field_type == "boolean":
            return bool(value)

        return value
