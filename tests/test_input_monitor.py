"""输入监控模块测试。"""

import time
from unittest.mock import patch

import pytest

from health_reminder.detectors.input_monitor import InputMonitor


class TestInputMonitor:
    """InputMonitor 测试。"""

    def test_initial_state(self):
        """测试初始状态。"""
        monitor = InputMonitor()
        # 初始化时应记录当前时间
        assert monitor.last_activity_time <= time.time()
        assert monitor.last_activity_time > time.time() - 1

    def test_is_active_within(self):
        """测试活跃判断。"""
        monitor = InputMonitor()
        # 刚初始化，应该在任何时间窗口内都是活跃的
        assert monitor.is_active_within(60.0) is True

    def test_is_inactive_after_timeout(self):
        """测试超时后判定为不活跃。"""
        monitor = InputMonitor()
        # 手动设置最后活动时间为很久以前
        monitor._last_activity_time = time.time() - 600  # 10分钟前
        assert monitor.is_active_within(300.0) is False  # 5分钟窗口

    def test_update_activity_time(self):
        """测试更新活动时间。"""
        monitor = InputMonitor()
        monitor._last_activity_time = time.time() - 100  # 设为100秒前

        before = time.time()
        monitor._update_activity_time()
        after = time.time()

        assert monitor.last_activity_time >= before
        assert monitor.last_activity_time <= after

    def test_keyboard_event_updates_time(self):
        """测试键盘事件更新时间。"""
        monitor = InputMonitor()
        monitor._last_activity_time = time.time() - 100

        monitor._on_keyboard_event(None)

        # 时间应该已更新到接近当前时间
        assert monitor.is_active_within(1.0) is True

    def test_mouse_event_updates_time(self):
        """测试鼠标事件更新时间。"""
        monitor = InputMonitor()
        monitor._last_activity_time = time.time() - 100

        monitor._on_mouse_event(None)

        assert monitor.is_active_within(1.0) is True
