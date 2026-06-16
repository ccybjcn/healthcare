"""工作会话追踪模块。

综合人脸检测和输入监控结果，追踪连续工作时长，
并在超过阈值时触发提醒。
"""

import logging
import threading
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable, Optional

from ..config import AppConfig
from ..detectors.face_detector import FaceDetector
from ..detectors.input_monitor import InputMonitor

logger = logging.getLogger(__name__)


class UserState(Enum):
    """用户状态枚举。"""

    WORKING = auto()
    AWAY = auto()
    RESTING = auto()


@dataclass
class SessionInfo:
    """会话信息。"""

    state: UserState = UserState.AWAY
    work_start_time: Optional[float] = None
    total_work_seconds: float = 0.0
    last_check_time: float = field(default_factory=time.time)


class SessionTracker:
    """工作会话追踪器。

    综合人脸检测和输入监控结果判断用户状态，
    追踪连续工作时长并触发提醒回调。
    """

    def __init__(
        self,
        config: AppConfig,
        face_detector: Optional[FaceDetector] = None,
        input_monitor: Optional[InputMonitor] = None,
        on_break_needed: Optional[Callable[[], None]] = None,
        on_status_updated: Optional[Callable[[float], None]] = None,
    ):
        """初始化会话追踪器。

        Args:
            config: 应用配置。
            face_detector: 人脸检测器实例。
            input_monitor: 输入监控器实例。
            on_break_needed: 需要休息时的回调函数。
            on_status_updated: 工作时间更新时的回调函数，参数为当前工作分钟数。
        """
        self._config = config
        self._face_detector = face_detector
        self._input_monitor = input_monitor
        self._on_break_needed = on_break_needed
        self._on_status_updated = on_status_updated

        self._session = SessionInfo()
        self._is_running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._reminder_sent = False
        self._stop_event = threading.Event()

    @property
    def session_info(self) -> SessionInfo:
        """获取当前会话信息。"""
        with self._lock:
            return SessionInfo(
                state=self._session.state,
                work_start_time=self._session.work_start_time,
                total_work_seconds=self._session.total_work_seconds,
                last_check_time=self._session.last_check_time,
            )

    @property
    def work_duration_minutes(self) -> float:
        """当前连续工作时长（分钟）。"""
        with self._lock:
            return self._session.total_work_seconds / 60.0

    def start(self) -> None:
        """启动会话追踪。"""
        if self._is_running:
            return

        self._is_running = True
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._tracking_loop,
            name="SessionTracker",
            daemon=True,
        )
        self._thread.start()
        logger.info("会话追踪已启动")

    def stop(self) -> None:
        """停止会话追踪。"""
        self._is_running = False
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        logger.info("会话追踪已停止")

    def update_config(self, config: AppConfig) -> None:
        """动态更新配置（立即生效）。

        Args:
            config: 新的应用配置。
        """
        with self._lock:
            old_threshold = self._config.work_duration_minutes
            self._config = config
            # 如果阈值增大，且之前已发送提醒，重置提醒状态
            if config.work_duration_minutes > old_threshold:
                self._reminder_sent = False
        logger.info("会话追踪配置已更新")

    def update_detectors(
        self,
        face_detector: Optional[FaceDetector] = None,
        input_monitor: Optional[InputMonitor] = None,
    ) -> None:
        """更新检测器引用（用于热插拔检测器）。

        Args:
            face_detector: 新的人脸检测器实例。
            input_monitor: 新的输入监控器实例。
        """
        with self._lock:
            self._face_detector = face_detector
            self._input_monitor = input_monitor
        logger.info("检测器引用已更新")

    def reset(self) -> None:
        """重置工作计时（用户确认已休息时调用）。"""
        with self._lock:
            self._session.total_work_seconds = 0.0
            self._session.work_start_time = None
            self._session.state = UserState.RESTING
            self._reminder_sent = False
        logger.info("工作计时已重置")

    def _is_user_present(self) -> bool:
        """判断用户是否在电脑前。

        综合人脸检测和输入活动来判断：
        - 人脸检测到 OR 近期有输入活动 → 用户在使用

        Returns:
            用户是否在使用电脑。
        """
        face_detected = False
        input_active = False

        if self._face_detector:
            face_detected = self._face_detector.is_face_detected

        if self._input_monitor:
            # 5分钟内有输入活动视为活跃
            away_seconds = self._config.away_timeout_minutes * 60
            input_active = self._input_monitor.is_active_within(away_seconds)

        return face_detected or input_active

    def _tracking_loop(self) -> None:
        """会话追踪循环（后台线程）。"""
        check_interval = 10.0  # 每10秒检查一次

        while self._is_running and not self._stop_event.is_set():
            self._update_session()
            self._stop_event.wait(timeout=check_interval)

    def _update_session(self) -> None:
        """更新会话状态。"""
        now = time.time()
        is_present = self._is_user_present()

        with self._lock:
            previous_state = self._session.state

            if is_present:
                if self._session.state != UserState.WORKING:
                    # 用户从离开状态回来，开始计时
                    self._session.state = UserState.WORKING
                    self._session.work_start_time = now
                    logger.debug("用户开始工作")

                # 累计工作时间
                time_since_last_check = now - self._session.last_check_time
                self._session.total_work_seconds += time_since_last_check

                # 检查是否需要提醒
                work_minutes = self._session.total_work_seconds / 60.0
                threshold = self._config.work_duration_minutes

                if work_minutes >= threshold and not self._reminder_sent:
                    self._reminder_sent = True
                    logger.info(
                        "连续工作 %.1f 分钟，触发休息提醒",
                        work_minutes,
                    )
                    # 在锁外调用回调以避免死锁
                    if self._on_break_needed:
                        threading.Thread(
                            target=self._on_break_needed,
                            daemon=True,
                        ).start()

            else:
                # 用户不在电脑前
                if self._session.state == UserState.WORKING:
                    # 检查是否离开足够长时间以重置
                    away_seconds = self._config.away_timeout_minutes * 60
                    if self._input_monitor:
                        time_since_activity = (
                            now - self._input_monitor.last_activity_time
                        )
                    else:
                        time_since_activity = away_seconds + 1

                    if time_since_activity >= away_seconds:
                        self._session.state = UserState.AWAY
                        self._session.total_work_seconds = 0.0
                        self._session.work_start_time = None
                        self._reminder_sent = False
                        logger.info("用户离开超时，工作计时已重置")

            self._session.last_check_time = now
            work_minutes_now = self._session.total_work_seconds / 60.0

        # 在锁外调用状态更新回调
        if self._on_status_updated:
            self._on_status_updated(work_minutes_now)
