"""输入设备监控模块。

使用 pynput 监听键盘和鼠标事件，判断用户是否在使用电脑。
仅记录活动时间戳，不记录任何具体按键或位置信息。
"""

import logging
import threading
import time
from typing import Optional

from pynput import keyboard, mouse

logger = logging.getLogger(__name__)


class InputMonitor:
    """输入设备监控器。

    监听键盘和鼠标事件，仅记录最后活动时间。
    不记录任何具体按键内容或鼠标位置，保护用户隐私。
    """

    def __init__(self):
        """初始化输入监控器。"""
        self._last_activity_time: float = time.time()
        self._is_running = False
        self._lock = threading.Lock()
        self._keyboard_listener: Optional[keyboard.Listener] = None
        self._mouse_listener: Optional[mouse.Listener] = None

    @property
    def last_activity_time(self) -> float:
        """最后一次输入活动的时间戳。"""
        with self._lock:
            return self._last_activity_time

    def is_active_within(self, seconds: float) -> bool:
        """判断用户在指定时间内是否有输入活动。

        Args:
            seconds: 时间窗口（秒）。

        Returns:
            是否在时间窗口内有活动。
        """
        with self._lock:
            return (time.time() - self._last_activity_time) < seconds

    def start(self) -> None:
        """启动输入监控。"""
        if self._is_running:
            return

        self._is_running = True

        # 启动键盘监听
        self._keyboard_listener = keyboard.Listener(
            on_press=self._on_keyboard_event,
            on_release=None,
        )
        self._keyboard_listener.daemon = True
        self._keyboard_listener.start()

        # 启动鼠标监听
        self._mouse_listener = mouse.Listener(
            on_move=self._on_mouse_event,
            on_click=self._on_mouse_event,
            on_scroll=self._on_mouse_event,
        )
        self._mouse_listener.daemon = True
        self._mouse_listener.start()

        logger.info("输入设备监控已启动")

    def stop(self) -> None:
        """停止输入监控。"""
        self._is_running = False

        if self._keyboard_listener:
            self._keyboard_listener.stop()
            self._keyboard_listener = None

        if self._mouse_listener:
            self._mouse_listener.stop()
            self._mouse_listener = None

        logger.info("输入设备监控已停止")

    def _on_keyboard_event(self, *args) -> None:
        """键盘事件回调。仅更新时间戳，不记录按键内容。"""
        self._update_activity_time()

    def _on_mouse_event(self, *args) -> None:
        """鼠标事件回调。仅更新时间戳，不记录位置信息。"""
        self._update_activity_time()

    def _update_activity_time(self) -> None:
        """更新最后活动时间。"""
        with self._lock:
            self._last_activity_time = time.time()
