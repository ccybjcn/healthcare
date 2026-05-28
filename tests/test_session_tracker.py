"""会话追踪模块测试。"""

import time
from unittest.mock import MagicMock, patch

import pytest

from health_reminder.config import AppConfig
from health_reminder.services.session_tracker import SessionTracker, UserState


class TestSessionTracker:
    """SessionTracker 测试。"""

    def _create_tracker(self, **config_kwargs) -> SessionTracker:
        """创建测试用的追踪器。"""
        config = AppConfig(**config_kwargs)
        return SessionTracker(config=config)

    def test_initial_state(self):
        """测试初始状态。"""
        tracker = self._create_tracker()
        info = tracker.session_info
        assert info.state == UserState.AWAY
        assert info.total_work_seconds == 0.0
        assert tracker.work_duration_minutes == 0.0

    def test_reset(self):
        """测试重置计时。"""
        tracker = self._create_tracker()
        # 模拟一些工作时间
        tracker._session.total_work_seconds = 3600.0
        tracker._session.state = UserState.WORKING
        tracker._reminder_sent = True

        tracker.reset()

        assert tracker._session.total_work_seconds == 0.0
        assert tracker._session.state == UserState.RESTING
        assert tracker._reminder_sent is False

    def test_is_user_present_with_input_monitor(self):
        """测试通过输入监控判断用户在线。"""
        config = AppConfig(away_timeout_minutes=5)
        mock_input = MagicMock()
        mock_input.is_active_within.return_value = True

        tracker = SessionTracker(
            config=config,
            input_monitor=mock_input,
        )

        assert tracker._is_user_present() is True
        mock_input.is_active_within.assert_called_once_with(300.0)

    def test_is_user_present_with_face_detector(self):
        """测试通过人脸检测判断用户在线。"""
        config = AppConfig()
        mock_face = MagicMock()
        mock_face.is_face_detected = True

        tracker = SessionTracker(
            config=config,
            face_detector=mock_face,
        )

        assert tracker._is_user_present() is True

    def test_is_user_absent(self):
        """测试用户不在电脑前。"""
        config = AppConfig()
        mock_face = MagicMock()
        mock_face.is_face_detected = False
        mock_input = MagicMock()
        mock_input.is_active_within.return_value = False

        tracker = SessionTracker(
            config=config,
            face_detector=mock_face,
            input_monitor=mock_input,
        )

        assert tracker._is_user_present() is False

    def test_break_callback_triggered(self):
        """测试超时后触发休息回调。"""
        callback = MagicMock()
        config = AppConfig(work_duration_minutes=1)  # 1分钟触发

        mock_input = MagicMock()
        mock_input.is_active_within.return_value = True
        mock_input.last_activity_time = time.time()

        tracker = SessionTracker(
            config=config,
            input_monitor=mock_input,
            on_break_needed=callback,
        )

        # 模拟已工作超过阈值
        tracker._session.total_work_seconds = 61.0
        tracker._session.state = UserState.WORKING
        tracker._session.last_check_time = time.time() - 10

        tracker._update_session()

        # 回调应该被触发（在新线程中）
        assert tracker._reminder_sent is True

    def test_work_duration_minutes_property(self):
        """测试工作时长属性。"""
        tracker = self._create_tracker()
        tracker._session.total_work_seconds = 1800.0  # 30分钟
        assert tracker.work_duration_minutes == 30.0
