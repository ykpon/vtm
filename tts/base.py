from abc import ABC, abstractmethod
from typing import Any


class TTSEngine(ABC):
    """Base class for TTS engines."""

    name: str = "base"
    description: str = ""

    def __init__(self):
        self._config: dict[str, Any] = {}

    @abstractmethod
    def get_config_schema(self) -> dict[str, dict]:
        """Return config schema: {param_name: {type, default, min, max, description}}."""

    @abstractmethod
    def synthesize(self, text: str, output_path: str) -> None:
        """Synthesize text to a WAV file at output_path."""

    def get_sample_rate(self) -> int:
        """Return the sample rate of produced audio."""
        return 22050

    def set_config(self, key: str, value: str) -> str:
        schema = self.get_config_schema()
        if key not in schema:
            available = ", ".join(schema.keys()) or "(none)"
            return f"Unknown parameter '{key}'. Available: {available}"

        spec = schema[key]
        try:
            typed_value = spec["type"](value)
        except (ValueError, TypeError):
            return f"Invalid value '{value}' for '{key}' (expected {spec['type'].__name__})"

        if "min" in spec and typed_value < spec["min"]:
            return f"Value for '{key}' must be >= {spec['min']}"
        if "max" in spec and typed_value > spec["max"]:
            return f"Value for '{key}' must be <= {spec['max']}"

        self._config[key] = typed_value
        return f"Set {key} = {typed_value}"

    def get_config(self) -> dict[str, Any]:
        schema = self.get_config_schema()
        result = {}
        for key, spec in schema.items():
            result[key] = self._config.get(key, spec.get("default"))
        return result

    def get_config_value(self, key: str) -> Any:
        schema = self.get_config_schema()
        if key in self._config:
            return self._config[key]
        if key in schema:
            return schema[key].get("default")
        return None
