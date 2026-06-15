"""Configuration loader module."""
import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


class ConfigLoader:
    """Loads and validates configuration from YAML with environment variable overrides."""

    REQUIRED_FIELDS = ["n_servers", "sla_days", "arrival_rate", "service_rate"]

    DEFAULT_VALUES = {
        "n_servers": 2,
        "sla_days": 5.0,
        "arrival_rate": 0.3,
        "service_rate": 0.2,
    }

    ENV_MAPPING = {
        "SLA_BASE_DAYS": "sla_days",
        "N_SERVERS": "n_servers",
        "ARRIVAL_RATE": "arrival_rate",
        "SERVICE_RATE": "service_rate",
    }

    def __init__(self, config_path: Optional[str] = None):
        """Initialize ConfigLoader.

        Args:
            config_path: Path to config.yaml file. If None, uses default path.
        """
        self.config_path = config_path
        self._config: Dict[str, Any] = {}

    def load_yaml(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """Load configuration from YAML file.

        Args:
            config_path: Path to YAML file. Defaults to self.config_path.

        Returns:
            Configuration dictionary.

        Raises:
            FileNotFoundError: If config file does not exist.
            yaml.YAMLError: If YAML parsing fails.
        """
        path = config_path or self.config_path
        if not path:
            raise ValueError("No config path provided")

        with open(path, "r", encoding="utf-8") as f:
            self._config = yaml.safe_load(f) or {}

        return self._config

    def load_env_overrides(self) -> Dict[str, Any]:
        """Apply environment variable overrides to configuration.

        Environment variables:
            SLA_BASE_DAYS: Override sla_days
            N_SERVERS: Override n_servers
            ARRIVAL_RATE: Override arrival_rate
            SERVICE_RATE: Override service_rate

        Returns:
            Updated configuration dictionary.
        """
        for env_var, config_key in self.ENV_MAPPING.items():
            env_value = os.environ.get(env_var)
            if env_value is not None:
                # Convert to appropriate type
                if config_key in ("n_servers",):
                    self._config[config_key] = int(env_value)
                else:
                    self._config[config_key] = float(env_value)

        return self._config

    def validate_config(self) -> bool:
        """Validate that all required fields are present.

        Returns:
            True if valid.

        Raises:
            ValueError: If any required field is missing.
        """
        self._raise_on_invalid()
        return True

    def _raise_on_invalid(self) -> None:
        """Raise ValueError if configuration is invalid.

        Raises:
            ValueError: With field name and expected type if validation fails.
        """
        for field in self.REQUIRED_FIELDS:
            if field not in self._config:
                raise ValueError(f"Missing required field: {field}")

        self._validate_types()
        self._apply_defaults()

    def _validate_types(self) -> None:
        """Validate field types.

        Raises:
            ValueError: If any field has incorrect type.
        """
        if not isinstance(self._config.get("n_servers"), int) or self._config["n_servers"] <= 0:
            raise ValueError("n_servers must be a positive integer")

        if not isinstance(self._config.get("sla_days"), (int, float)) or self._config["sla_days"] <= 0:
            raise ValueError("sla_days must be a positive number")

        arrival_rate = self._config.get("arrival_rate", -1)
        service_rate = self._config.get("service_rate", -1)

        if not isinstance(arrival_rate, (int, float)) or not (0 < arrival_rate < 1):
            raise ValueError("arrival_rate must be a float in (0, 1) interval")

        if not isinstance(service_rate, (int, float)) or not (0 < service_rate < 1):
            raise ValueError("service_rate must be a float in (0, 1) interval")

    def _apply_defaults(self) -> None:
        """Apply default values for missing fields."""
        for key, default_value in self.DEFAULT_VALUES.items():
            if key not in self._config:
                self._config[key] = default_value

    def get_config(self) -> Dict[str, Any]:
        """Get the complete configuration dictionary.

        Returns:
            Configuration dictionary with all fields.
        """
        return self._config.copy()

    def get_scenario(self, name: str) -> Dict[str, Any]:
        """Get a named scenario configuration.

        Args:
            name: Scenario name (e.g. 'baseline', 'upgraded').

        Returns:
            Configuration dictionary for the specified scenario.

        Raises:
            KeyError: If the scenario does not exist.
        """
        scenarios = self._config.get("scenarios", {})
        if name not in scenarios:
            raise KeyError(f"Scenario '{name}' not found. Available: {list(scenarios.keys())}")
        return scenarios[name].copy()

    def list_scenarios(self) -> list:
        """Return list of available scenario names.

        Returns:
            List of scenario names.
        """
        scenarios = self._config.get("scenarios", {})
        return list(scenarios.keys())

    def to_json(self) -> str:
        """Serialize configuration to JSON string.

        Returns:
            JSON string representation of the configuration.
        """
        import json
        config_copy = self._config.copy()
        # Remove internal keys that shouldn't be serialized to JSON
        return json.dumps(config_copy, indent=2, ensure_ascii=False)

    @staticmethod
    def from_json(json_str: str) -> "ConfigLoader":
        """Restore ConfigLoader from JSON string.

        Args:
            json_str: JSON string representation of configuration.

        Returns:
            New ConfigLoader instance with loaded configuration.

        Raises:
            ValueError: If JSON parsing fails or config is invalid.
        """
        import json
        loader = ConfigLoader()
        try:
            loader._config = json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}")
        return loader

    def to_file(self, path: str) -> None:
        """Save configuration to JSON file.

        Args:
            path: File path to save configuration to.

        Raises:
            IOError: If file cannot be written.
        """
        import json
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self._config, f, indent=2, ensure_ascii=False)

    @staticmethod
    def from_file(path: str) -> "ConfigLoader":
        """Load configuration from JSON file.

        Args:
            path: File path to load configuration from.

        Returns:
            New ConfigLoader instance with loaded configuration.

        Raises:
            FileNotFoundError: If file does not exist.
            ValueError: If JSON parsing fails.
        """
        import json
        loader = ConfigLoader(config_path=path)
        with open(path, "r", encoding="utf-8") as f:
            try:
                loader._config = json.load(f)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON in {path}: {e}")
        return loader


def load_config(config_path: str) -> Dict[str, Any]:
    """Convenience function to load and validate configuration.

    Args:
        config_path: Path to config.yaml file.

    Returns:
        Validated configuration dictionary.
    """
    loader = ConfigLoader(config_path)
    loader.load_yaml()
    loader.load_env_overrides()
    loader.validate_config()
    return loader.get_config()