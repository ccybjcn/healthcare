"""配置管理模块。

负责加载、保存和管理应用配置，配置存储在本地JSON文件中。
"""

import json
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

# 配置文件默认目录
CONFIG_DIR = Path.home() / ".health_reminder"
CONFIG_FILE = CONFIG_DIR / "config.json"


@dataclass
class AppConfig:
    """应用配置数据类。"""

    work_duration_minutes: int = 60
    break_duration_minutes: int = 5
    face_detection_interval_seconds: int = 30
    away_timeout_minutes: int = 5
    enable_camera: bool = True
    enable_input_monitor: bool = True

    def to_dict(self) -> dict:
        """转换为字典。"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "AppConfig":
        """从字典创建配置实例。"""
        valid_fields = {f.name for f in field(cls) if False} or set(asdict(cls()).keys())
        filtered_data = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered_data)


def load_config(config_path: Path = CONFIG_FILE) -> AppConfig:
    """加载配置文件。

    如果配置文件不存在，创建默认配置并保存。

    Args:
        config_path: 配置文件路径。

    Returns:
        应用配置实例。
    """
    if config_path.exists():
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
            logger.info("已加载配置文件: %s", config_path)
            return AppConfig(**{
                k: v for k, v in data.items()
                if k in AppConfig.__dataclass_fields__
            })
        except (json.JSONDecodeError, TypeError) as e:
            logger.warning("配置文件解析失败，使用默认配置: %s", e)

    config = AppConfig()
    save_config(config, config_path)
    return config


def save_config(config: AppConfig, config_path: Path = CONFIG_FILE) -> None:
    """保存配置到文件。

    Args:
        config: 应用配置实例。
        config_path: 配置文件路径。
    """
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(config.to_dict(), indent=4, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info("配置已保存: %s", config_path)
