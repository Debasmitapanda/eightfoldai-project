import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class OutputValidator:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.fields_config = config.get("fields", [])

    def validate(self, projected_candidate: Dict[str, Any]) -> List[str]:
        # validates the generated output against schema constraints
        errors = []

        for field_cfg in self.fields_config:
            path = field_cfg.get("path")
            field_type = field_cfg.get("type")
            required = field_cfg.get("required", False)

            output_key = path

            if output_key not in projected_candidate:
                if required:
                    errors.append(f"Required field '{output_key}' is missing from projected output.")
                continue

            value = projected_candidate[output_key]

            if value is None:
                if required:
                    errors.append(f"Required field '{output_key}' is null.")
                continue

            if field_type == "string":
                if not isinstance(value, str):
                    errors.append(f"Field '{output_key}' expected type 'string', got '{type(value).__name__}'.")
            elif field_type == "number":
                if not isinstance(value, (int, float)):
                    errors.append(f"Field '{output_key}' expected type 'number', got '{type(value).__name__}'.")
            elif field_type in ["array", "string[]"]:
                if not isinstance(value, list):
                    errors.append(f"Field '{output_key}' expected type 'array' or 'string[]', got '{type(value).__name__}'.")
            elif field_type == "boolean":
                if not isinstance(value, bool):
                    errors.append(f"Field '{output_key}' expected type 'boolean', got '{type(value).__name__}'.")

        return errors
