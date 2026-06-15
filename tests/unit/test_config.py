"""Unit tests for configuration loader."""
import os
import tempfile
from pathlib import Path

import pytest
import yaml

from firmware_mttr_simulator.config.loader import ConfigLoader, load_config


class TestConfigLoader:
    """Tests for ConfigLoader class."""

    def test_load_yaml_basic(self):
        """Test loading basic YAML configuration."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            result = loader.load_yaml()
            assert result["n_servers"] == 2
            assert result["sla_days"] == 5.0
            assert result["arrival_rate"] == 0.3
            assert result["service_rate"] == 0.2
        finally:
            os.unlink(temp_path)

    def test_load_yaml_file_not_found(self):
        """Test that FileNotFoundError is raised for missing file."""
        loader = ConfigLoader("/nonexistent/path/config.yaml")
        with pytest.raises(FileNotFoundError):
            loader.load_yaml()

    def test_env_overrides(self):
        """Test environment variable overrides."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            os.environ["ARRIVAL_RATE"] = "0.5"
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            loader.load_env_overrides()
            assert loader._config["arrival_rate"] == 0.5
        finally:
            os.unlink(temp_path)
            if "ARRIVAL_RATE" in os.environ:
                del os.environ["ARRIVAL_RATE"]

    def test_validate_config_success(self):
        """Test successful validation of valid config."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            assert loader.validate_config() is True
        finally:
            os.unlink(temp_path)

    def test_validate_config_missing_field(self):
        """Test validation fails when required field is missing."""
        config_data = {
            "n_servers": 2,
            # missing sla_days, arrival_rate, service_rate
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            with pytest.raises(ValueError, match="Missing required field"):
                loader.validate_config()
        finally:
            os.unlink(temp_path)

    def test_validate_config_invalid_n_servers(self):
        """Test validation fails for negative n_servers."""
        config_data = {
            "n_servers": -1,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            with pytest.raises(ValueError, match="n_servers must be a positive integer"):
                loader.validate_config()
        finally:
            os.unlink(temp_path)

    def test_validate_config_invalid_sla_days(self):
        """Test validation fails for non-positive sla_days."""
        config_data = {
            "n_servers": 2,
            "sla_days": 0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            with pytest.raises(ValueError, match="sla_days must be a positive number"):
                loader.validate_config()
        finally:
            os.unlink(temp_path)

    def test_validate_config_rate_out_of_range(self):
        """Test validation fails when rate is outside (0, 1)."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 1.5,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            with pytest.raises(ValueError, match="arrival_rate must be a float in"):
                loader.validate_config()
        finally:
            os.unlink(temp_path)

    def test_apply_defaults(self):
        """Test that default values are applied for missing fields."""
        config_data = {
            "n_servers": 2,
            # other fields missing
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            loader._apply_defaults()
            assert loader._config["sla_days"] == 5.0
            assert loader._config["arrival_rate"] == 0.3
            assert loader._config["service_rate"] == 0.2
        finally:
            os.unlink(temp_path)

    def test_get_config_returns_copy(self):
        """Test that get_config returns a copy, not the original."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            config1 = loader.get_config()
            config2 = loader.get_config()
            assert config1 is not config2
            assert config1 == config2
        finally:
            os.unlink(temp_path)


    def test_get_scenario(self):
        """Test getting a named scenario."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
            "scenarios": {
                "baseline": {
                    "n_servers": 2,
                    "sla_days": 5.0,
                    "arrival_rate": 0.3,
                    "service_rate": 0.2,
                },
                "upgraded": {
                    "n_servers": 3,
                    "sla_days": 5.0,
                    "arrival_rate": 0.3,
                    "service_rate": 0.2,
                },
            },
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            scenario = loader.get_scenario("upgraded")
            assert scenario["n_servers"] == 3
            assert scenario["sla_days"] == 5.0
        finally:
            os.unlink(temp_path)

    def test_get_scenario_not_found(self):
        """Test KeyError is raised for missing scenario."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
            "scenarios": {
                "baseline": {
                    "n_servers": 2,
                    "sla_days": 5.0,
                    "arrival_rate": 0.3,
                    "service_rate": 0.2,
                },
            },
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            with pytest.raises(KeyError, match="Scenario 'missing' not found"):
                loader.get_scenario("missing")
        finally:
            os.unlink(temp_path)

    def test_list_scenarios(self):
        """Test listing available scenarios."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
            "scenarios": {
                "baseline": {"n_servers": 2, "sla_days": 5.0, "arrival_rate": 0.3, "service_rate": 0.2},
                "upgraded": {"n_servers": 3, "sla_days": 5.0, "arrival_rate": 0.3, "service_rate": 0.2},
            },
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            scenarios = loader.list_scenarios()
            assert set(scenarios) == {"baseline", "upgraded"}
        finally:
            os.unlink(temp_path)


class TestConfigJsonSerialization:
    """Tests for JSON serialization methods."""

    def test_to_json(self):
        """Test serialization to JSON string."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            json_str = loader.to_json()
            assert "n_servers" in json_str
            assert "2" in json_str
            assert '"sla_days"' in json_str or '"sla_days":' in json_str
        finally:
            os.unlink(temp_path)

    def test_from_json(self):
        """Test restoration from JSON string."""
        json_str = '{"n_servers": 3, "sla_days": 7.0, "arrival_rate": 0.4, "service_rate": 0.25}'
        loader = ConfigLoader.from_json(json_str)
        assert loader._config["n_servers"] == 3
        assert loader._config["sla_days"] == 7.0
        assert loader._config["arrival_rate"] == 0.4
        assert loader._config["service_rate"] == 0.25

    def test_from_json_invalid(self):
        """Test that ValueError is raised for invalid JSON."""
        with pytest.raises(ValueError, match="Invalid JSON"):
            ConfigLoader.from_json("not valid json {")

    def test_to_json_roundtrip(self):
        """Test JSON roundtrip serialization."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader(temp_path)
            loader.load_yaml()
            json_str = loader.to_json()
            loader2 = ConfigLoader.from_json(json_str)
            assert loader2._config["n_servers"] == loader._config["n_servers"]
            assert loader2._config["sla_days"] == loader._config["sla_days"]
            assert loader2._config["arrival_rate"] == loader._config["arrival_rate"]
            assert loader2._config["service_rate"] == loader._config["service_rate"]
        finally:
            os.unlink(temp_path)

    def test_to_file(self):
        """Test saving configuration to JSON file."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config_data, f)
            temp_yaml_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            temp_json_path = f.name

        try:
            loader = ConfigLoader(temp_yaml_path)
            loader.load_yaml()
            loader.to_file(temp_json_path)

            # Verify file was written
            with open(temp_json_path, "r", encoding="utf-8") as f:
                content = f.read()
                assert "n_servers" in content
                assert "2" in content
        finally:
            os.unlink(temp_yaml_path)
            if os.path.exists(temp_json_path):
                os.unlink(temp_json_path)

    def test_from_file(self):
        """Test loading configuration from JSON file."""
        config_data = {
            "n_servers": 3,
            "sla_days": 7.0,
            "arrival_rate": 0.4,
            "service_rate": 0.25,
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            import json
            json.dump(config_data, f)
            temp_path = f.name

        try:
            loader = ConfigLoader.from_file(temp_path)
            assert loader._config["n_servers"] == 3
            assert loader._config["sla_days"] == 7.0
            assert loader._config["arrival_rate"] == 0.4
            assert loader._config["service_rate"] == 0.25
        finally:
            os.unlink(temp_path)

    def test_from_file_not_found(self):
        """Test that FileNotFoundError is raised for missing file."""
        with pytest.raises(FileNotFoundError):
            ConfigLoader.from_file("/nonexistent/path/config.json")

    def test_from_file_invalid_json(self):
        """Test that ValueError is raised for invalid JSON file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("not valid json")
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="Invalid JSON"):
                ConfigLoader.from_file(temp_path)
        finally:
            os.unlink(temp_path)

    def test_to_file_from_file_roundtrip(self):
        """Test file roundtrip serialization."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config_data, f)
            temp_yaml_path = f.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            temp_json_path = f.name

        try:
            loader = ConfigLoader(temp_yaml_path)
            loader.load_yaml()
            loader.to_file(temp_json_path)

            loader2 = ConfigLoader.from_file(temp_json_path)
            assert loader2._config["n_servers"] == loader._config["n_servers"]
            assert loader2._config["sla_days"] == loader._config["sla_days"]
            assert loader2._config["arrival_rate"] == loader._config["arrival_rate"]
            assert loader2._config["service_rate"] == loader._config["service_rate"]
        finally:
            os.unlink(temp_yaml_path)
            if os.path.exists(temp_json_path):
                os.unlink(temp_json_path)


class TestLoadConfig:
    """Tests for the load_config convenience function."""

    def test_load_config_valid(self):
        """Test load_config with valid file."""
        config_data = {
            "n_servers": 2,
            "sla_days": 5.0,
            "arrival_rate": 0.3,
            "service_rate": 0.2,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config_data, f)
            temp_path = f.name

        try:
            config = load_config(temp_path)
            assert config["n_servers"] == 2
            assert config["sla_days"] == 5.0
        finally:
            os.unlink(temp_path)