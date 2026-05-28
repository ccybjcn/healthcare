"""应用入口点。

支持通过 `python -m health_reminder` 启动应用。
"""

import logging
import sys


def setup_logging() -> None:
    """配置日志系统。"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )


def main() -> None:
    """应用入口函数。"""
    setup_logging()
    logger = logging.getLogger(__name__)

    try:
        try:
            from .app import HealthReminderApp
        except ImportError:
            from health_reminder.app import HealthReminderApp

        logger.info("=" * 50)
        logger.info("健康提醒工具 v0.1.0")
        logger.info("=" * 50)

        app = HealthReminderApp()
        app.run()

    except KeyboardInterrupt:
        logger.info("用户中断，正在退出...")
    except Exception as e:
        logger.error("应用运行出错: %s", e, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
