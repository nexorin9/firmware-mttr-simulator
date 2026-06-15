"""配置层端到端集成测试."""
import json
import os
import tempfile
from pathlib import Path

import pytest
from firmware_mttr_simulator.config.loader import ConfigLoader


class TestConfigIntegration:
    """配置层全链路集成测试."""

    @pytest.fixture
    def config_path(self):
        """返回测试用 config.yaml 路径."""
        return str(Path(__file__).parent.parent.parent / "config.yaml")

    @pytest.fixture
    def loader(self, config_path):
        """创建 ConfigLoader 实例并加载 YAML."""
        loader = ConfigLoader(config_path)
        loader.load_yaml()
        return loader

    def test_load_yaml_multi_scenario(self, loader):
        """加载 config.yaml，验证多场景切换后参数正确."""
        scenarios = loader.list_scenarios()
        assert "baseline" in scenarios
        assert "upgraded" in scenarios

        baseline = loader.get_scenario("baseline")
        assert baseline["n_servers"] == 2
        assert baseline["sla_days"] == 5
        assert baseline["arrival_rate"] == 0.3
        assert baseline["service_rate"] == 0.2

        upgraded = loader.get_scenario("upgraded")
        assert upgraded["n_servers"] == 3
        assert upgraded["sla_days"] == 5
        assert upgraded["arrival_rate"] == 0.3
        assert upgraded["service_rate"] == 0.2

    def test_env_override(self, config_path, monkeypatch):
        """设置环境变量 ARRIVAL_RATE=0.5，验证覆盖生效."""
        monkeypatch.setenv("ARRIVAL_RATE", "0.5")
        loader = ConfigLoader(config_path)
        loader.load_yaml()
        loader.load_env_overrides()
        config = loader.get_config()
        assert config["arrival_rate"] == 0.5

    def test_json_roundtrip(self, loader):
        """验证 to_json→from_json 往返后配置一致."""
        config = loader.get_config()
        json_str = loader.to_json()
        restored = ConfigLoader.from_json(json_str)
        restored_config = restored.get_config()
        assert restored_config["n_servers"] == config["n_servers"]
        assert restored_config["sla_days"] == config["sla_days"]
        assert restored_config["arrival_rate"] == config["arrival_rate"]
        assert restored_config["service_rate"] == config["service_rate"]

    def test_invalid_config_raises(self, config_path, monkeypatch):
        """验证无效配置抛出 ValueError."""
        monkeypatch.setenv("N_SERVERS", "-1")
        loader = ConfigLoader(config_path)
        loader.load_yaml()
        loader.load_env_overrides()
        with pytest.raises(ValueError):
            loader.validate_config()

    def test_file_io(self, loader):
        """验证文件 I/O 往返."""
        config = loader.get_config()
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            tmp_path = f.name
        try:
            loader.to_file(tmp_path)
            restored = ConfigLoader.from_file(tmp_path)
            restored_config = restored.get_config()
            assert restored_config["n_servers"] == config["n_servers"]
            assert restored_config["arrival_rate"] == config["arrival_rate"]
        finally:
            Path(tmp_path).unlink(missing_ok=True)