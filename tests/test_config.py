"""配置模块测试。"""

import json
import tempfile
from pathlib import Path

import pytest

from health_reminder.config import AppConfig, load_config, save_config


class TestAppConfig:
    """AppConfig 数据类测试。"""

    def test_default_values(self):
        """测试默认配置值。"""
        config = AppConfig()
        assert config.work_duration_minutes == 60
        assert config.break_duration_minutes == 5
        assert config.face_detection_interval_seconds == 30
        assert config.away_timeout_minutes == 5
        assert config.enable_camera is True
        assert config.enable_input_monitor is True

    def test_custom_values(self):
        """测试自定义配置值。"""
        config = AppConfig(
            work_duration_minutes=45,
            break_duration_minutes=10,
            enable_camera=False,
        )
        assert config.work_duration_minutes == 45
        assert config.break_duration_minutes == 10
        assert config.enable_camera is False

    def test_to_dict(self):
        """测试转换为字典。"""
        config = AppConfig()
        data = config.to_dict()
        assert isinstance(data, dict)
        assert data["work_duration_minutes"] == 60
        assert "enable_camera" in data


class TestLoadSaveConfig:
    """配置加载和保存测试。"""

    def test_save_and_load(self, tmp_path):
        """测试保存和加载配置文件。"""
        config_path = tmp_path / "config.json"
        config = AppConfig(work_duration_minutes=45)

        save_config(config, config_path)
        assert config_path.exists()

        loaded = load_config(config_path)
        assert loaded.work_duration_minutes == 45

    def test_load_creates_default_when_missing(self, tmp_path):
        """测试文件不存在时创建默认配置。"""
        config_path = tmp_path / "nonexistent" / "config.json"
        config = load_config(config_path)

        assert config.work_duration_minutes == 60
        assert config_path.exists()

    def test_load_handles_corrupt_file(self, tmp_path):
        """测试处理损坏的配置文件。"""
        config_path = tmp_path / "config.json"
        config_path.write_text("invalid json{{{", encoding="utf-8")

        config = load_config(config_path)
        assert config.work_duration_minutes == 60  # 应返回默认值

    def test_load_ignores_unknown_fields(self, tmp_path):
        """测试忽略未知配置字段。"""
        config_path = tmp_path / "config.json"
        data = {
            "work_duration_minutes": 30,
            "unknown_field": "value",
        }
        config_path.write_text(json.dumps(data), encoding="utf-8")

        config = load_config(config_path)
        assert config.work_duration_minutes == 30
