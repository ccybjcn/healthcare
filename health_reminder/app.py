"""应用主逻辑模块。

协调各模块的初始化、启动和停止，作为应用的核心控制器。
"""

import logging
import threading
import time
from typing import Optional

from .config import AppConfig, load_config
from .detectors.face_detector import FaceDetector
from .detectors.input_monitor import InputMonitor
from .services.notification import NotificationService
from .services.session_tracker import SessionTracker
from .ui.settings_window import SettingsWindow
from .ui.tray_icon import TrayIcon

logger = logging.getLogger(__name__)


class HealthReminderApp:
    """健康提醒应用主类。

    协调所有模块的生命周期和交互。
    """

    def __init__(self):
        """初始化应用。"""
        self._config = load_config()
        self._face_detector: Optional[FaceDetector] = None
        self._input_monitor: Optional[InputMonitor] = None
        self._session_tracker: Optional[SessionTracker] = None
        self._notification_service = NotificationService(
            on_pause_requested=self._handle_pause,
            on_rest_acknowledged=self._handle_rest_acknowledged,
        )
        self._tray_icon: Optional[TrayIcon] = None
        self._status_updater_running = False
        self._status_update_event = threading.Event()
        self._is_paused = False

    def run(self) -> None:
        """启动应用。

        初始化所有模块并在主线程运行托盘图标。
        """
        logger.info("健康提醒应用启动中...")

        self._init_detectors()
        self._init_session_tracker()
        self._start_detectors()
        self._session_tracker.start()

        # 启动状态更新线程
        self._status_updater_running = True
        self._status_update_event.clear()
        status_thread = threading.Thread(
            target=self._status_update_loop,
            name="StatusUpdater",
            daemon=True,
        )
        status_thread.start()

        # 发送欢迎通知
        self._notification_service.send_welcome()

        # 创建并运行托盘图标（阻塞主线程）
        self._tray_icon = TrayIcon(
            on_reset=self._handle_reset,
            on_settings=self._handle_settings,
            on_quit=self._handle_quit,
            on_resume=self._handle_resume,
        )

        logger.info("应用已就绪，托盘图标启动中")
        self._tray_icon.start()  # 阻塞直到退出

    def _init_detectors(self) -> None:
        """初始化检测器。"""
        if self._config.enable_camera:
            try:
                self._face_detector = FaceDetector(
                    detection_interval=self._config.face_detection_interval_seconds,
                )
                logger.info("人脸检测器已初始化")
            except RuntimeError as e:
                logger.warning("人脸检测器初始化失败，将仅使用输入监控: %s", e)
                self._face_detector = None

        if self._config.enable_input_monitor:
            self._input_monitor = InputMonitor()
            logger.info("输入监控器已初始化")

    def _init_session_tracker(self) -> None:
        """初始化会话追踪器。"""
        self._session_tracker = SessionTracker(
            config=self._config,
            face_detector=self._face_detector,
            input_monitor=self._input_monitor,
            on_break_needed=self._handle_break_needed,
            on_status_updated=self._handle_status_updated,
        )

    def _start_detectors(self) -> None:
        """启动检测器。"""
        if self._face_detector:
            self._face_detector.start()
        if self._input_monitor:
            self._input_monitor.start()

    def _stop_detectors(self) -> None:
        """停止检测器。"""
        if self._face_detector:
            self._face_detector.stop()
        if self._input_monitor:
            self._input_monitor.stop()

    def _handle_break_needed(self) -> None:
        """处理需要休息的回调。"""
        work_minutes = self._session_tracker.work_duration_minutes
        self._notification_service.send_break_reminder(
            work_minutes=work_minutes,
            break_minutes=self._config.break_duration_minutes,
        )

    def _handle_rest_acknowledged(self) -> None:
        """处理用户确认休息（从弹窗点击"知道了，马上休息"）。

        重置计时并将托盘图标恢复为绿色。
        """
        if self._session_tracker:
            self._session_tracker.reset()
        if self._tray_icon:
            self._tray_icon.update_status(
                work_minutes=0,
                threshold_minutes=self._config.work_duration_minutes,
            )
        logger.info("用户确认休息，计时已重置，图标已恢复")

    def _handle_reset(self) -> None:
        """处理重置计时（从托盘菜单触发）。"""
        if self._session_tracker:
            self._session_tracker.reset()
        self._notification_service.send_reset_confirmation()
        logger.info("用户手动重置计时")

    def _handle_settings(self) -> None:
        """处理打开设置。"""
        settings = SettingsWindow(
            config=self._config,
            on_config_changed=self._on_config_changed,
        )
        settings.show()

    def _on_config_changed(self, new_config: AppConfig) -> None:
        """处理配置变更（所有设置立即生效）。

        Args:
            new_config: 新的配置。
        """
        old_config = self._config
        self._config = new_config

        # 更新会话追踪器配置（工作时长阈值、离开超时等立即生效）
        if self._session_tracker:
            self._session_tracker.update_config(new_config)

        # 处理人脸检测器变更
        self._apply_camera_changes(old_config, new_config)

        # 处理输入监控器变更
        self._apply_input_monitor_changes(old_config, new_config)

        # 更新会话追踪器的检测器引用
        if self._session_tracker:
            self._session_tracker.update_detectors(
                face_detector=self._face_detector,
                input_monitor=self._input_monitor,
            )

        logger.info("配置已更新并立即生效: %s", new_config.to_dict())

    def _apply_camera_changes(self, old: AppConfig, new: AppConfig) -> None:
        """应用摄像头相关配置变更。"""
        if new.enable_camera and not old.enable_camera:
            # 启用摄像头
            try:
                self._face_detector = FaceDetector(
                    detection_interval=new.face_detection_interval_seconds,
                )
                self._face_detector.start()
                logger.info("摄像头已启用")
            except RuntimeError as e:
                logger.warning("启用摄像头失败: %s", e)
                self._face_detector = None
        elif not new.enable_camera and old.enable_camera:
            # 禁用摄像头
            if self._face_detector:
                self._face_detector.stop()
                self._face_detector = None
                logger.info("摄像头已禁用")
        elif new.enable_camera and self._face_detector:
            # 更新检测间隔
            if new.face_detection_interval_seconds != old.face_detection_interval_seconds:
                self._face_detector.update_interval(new.face_detection_interval_seconds)

    def _apply_input_monitor_changes(self, old: AppConfig, new: AppConfig) -> None:
        """应用输入监控相关配置变更。"""
        if new.enable_input_monitor and not old.enable_input_monitor:
            # 启用输入监控
            self._input_monitor = InputMonitor()
            self._input_monitor.start()
            logger.info("输入监控已启用")
        elif not new.enable_input_monitor and old.enable_input_monitor:
            # 禁用输入监控
            if self._input_monitor:
                self._input_monitor.stop()
                self._input_monitor = None
                logger.info("输入监控已禁用")

    def _handle_pause(self) -> None:
        """处理暂停提醒请求。

        停止检测和会话追踪，但应用继续运行。
        用户可通过托盘菜单恢复。
        """
        if self._is_paused:
            return

        self._is_paused = True
        logger.info("用户请求暂停提醒，停止检测...")

        # 停止会话追踪
        if self._session_tracker:
            self._session_tracker.stop()
            self._session_tracker.reset()

        # 停止检测器
        self._stop_detectors()

        # 更新托盘图标状态
        if self._tray_icon:
            self._tray_icon.set_paused(True)

        logger.info("提醒已暂停，等待用户恢复")

    def _handle_resume(self) -> None:
        """处理恢复提醒请求。

        重新启动检测和会话追踪。
        """
        if not self._is_paused:
            return

        self._is_paused = False
        logger.info("用户请求恢复提醒，重新启动检测...")

        # 重新启动检测器
        self._start_detectors()

        # 重新启动会话追踪
        if self._session_tracker:
            self._session_tracker.start()

        # 更新托盘图标状态
        if self._tray_icon:
            self._tray_icon.set_paused(False)

        self._notification_service.send_reset_confirmation()
        logger.info("提醒已恢复")

    def _handle_quit(self) -> None:
        """处理退出应用。"""
        logger.info("正在退出应用...")
        self._status_updater_running = False
        self._status_update_event.set()

        if self._session_tracker:
            self._session_tracker.stop()

        self._stop_detectors()
        logger.info("应用已退出")

    def _handle_status_updated(self, work_minutes: float) -> None:
        """处理工作时间更新回调（每次session_tracker计算后立即调用）。

        Args:
            work_minutes: 当前工作分钟数。
        """
        if not self._is_paused and self._tray_icon:
            self._tray_icon.update_status(
                work_minutes=work_minutes,
                threshold_minutes=self._config.work_duration_minutes,
            )

    def _status_update_loop(self) -> None:
        """定期更新托盘图标状态（作为备份保障）。"""
        while self._status_updater_running:
            if not self._is_paused and self._tray_icon and self._session_tracker:
                work_minutes = self._session_tracker.work_duration_minutes
                self._tray_icon.update_status(
                    work_minutes=work_minutes,
                    threshold_minutes=self._config.work_duration_minutes,
                )

            self._status_update_event.wait(timeout=60.0)
