"""通知服务模块。

提供跨平台的桌面通知功能，用于提醒用户休息。
休息提醒使用自定义弹窗（屏幕中央），其他通知使用系统通知。
"""

import logging
import platform
import threading
import tkinter as tk
from typing import Callable, Optional

from plyer import notification

logger = logging.getLogger(__name__)


class NotificationService:
    """跨平台通知服务。

    休息提醒使用自定义 tkinter 弹窗（屏幕中央显示），
    其他通知使用 plyer 系统通知。
    """

    def __init__(
        self,
        app_name: str = "健康提醒",
        on_pause_requested: Optional[Callable[[], None]] = None,
        on_rest_acknowledged: Optional[Callable[[], None]] = None,
    ):
        """初始化通知服务。

        Args:
            app_name: 应用名称，显示在通知中。
            on_pause_requested: 用户请求暂停提醒时的回调函数。
            on_rest_acknowledged: 用户确认休息时的回调函数（重置计时）。
        """
        self._app_name = app_name
        self._system = platform.system()
        self._on_pause_requested = on_pause_requested
        self._on_rest_acknowledged = on_rest_acknowledged

    def send_break_reminder(self, work_minutes: float, break_minutes: int = 5) -> None:
        """发送休息提醒通知（屏幕中央弹窗）。

        Args:
            work_minutes: 已连续工作的分钟数。
            break_minutes: 建议休息的分钟数。
        """
        title = "🧘 该休息了！"
        message = (
            f"您已连续工作 {int(work_minutes)} 分钟，\n"
            f"建议休息 {break_minutes} 分钟。\n\n"
            "起来活动一下，喝杯水吧！"
        )
        # 使用自定义弹窗，显示在屏幕中央
        threading.Thread(
            target=self._show_center_popup,
            args=(title, message),
            daemon=True,
        ).start()

    def send_welcome(self) -> None:
        """发送启动欢迎通知。"""
        self._send_system_notification(
            title="健康提醒已启动",
            message="我会通过人脸检测，键盘和鼠标的活动检测，判断您是否持续长时间工作。在您连续工作过久时提醒您休息。祝工作顺利！请放心，我只会检测状态，不会收集，保存或传输人脸信息或键盘鼠标活动细节。",
            timeout=5,
        )

    def send_reset_confirmation(self) -> None:
        """发送计时重置确认通知。"""
        self._send_system_notification(
            title="✅ 计时已重置",
            message="休息得不错！继续保持健康的工作节奏。",
            timeout=5,
        )

    def _show_center_popup(self, title: str, message: str) -> None:
        """在屏幕中央显示自定义弹窗。

        Args:
            title: 弹窗标题。
            message: 弹窗内容。
        """
        try:
            root = tk.Tk()
            root.withdraw()
            popup = tk.Toplevel(root)
            popup.title(title)
            popup.attributes("-topmost", True)
            popup.resizable(False, False)

            # 窗口尺寸
            width = 380
            height = 220

            # 计算屏幕中央位置
            screen_width = popup.winfo_screenwidth()
            screen_height = popup.winfo_screenheight()
            x = (screen_width - width) // 2
            y = (screen_height - height) // 2
            popup.geometry(f"{width}x{height}+{x}+{y}")

            # 内容区域
            frame = tk.Frame(popup, padx=30, pady=20)
            frame.pack(fill=tk.BOTH, expand=True)

            # 标题标签
            title_label = tk.Label(
                frame,
                text=title,
                font=("", 16, "bold"),
            )
            title_label.pack(pady=(0, 10))

            # 消息标签
            msg_label = tk.Label(
                frame,
                text=message,
                font=("", 11),
                justify=tk.CENTER,
                wraplength=320,
            )
            msg_label.pack(pady=(0, 15))

            # 按钮区域
            btn_frame = tk.Frame(frame)
            btn_frame.pack()

            # 知道了，马上休息按钮
            def _rest_and_close():
                if self._on_rest_acknowledged:
                    self._on_rest_acknowledged()
                popup.destroy()

            ok_btn = tk.Button(
                btn_frame,
                text="知道了，马上休息",
                font=("", 10),
                command=_rest_and_close,
                width=18,
                height=1,
            )
            ok_btn.pack(side=tk.LEFT, padx=5)

            # 暂停提醒按钮
            def _pause_and_close():
                if self._on_pause_requested:
                    self._on_pause_requested()
                popup.destroy()

            pause_btn = tk.Button(
                btn_frame,
                text="知道了，请暂停提醒",
                font=("", 10),
                command=_pause_and_close,
                width=18,
                height=1,
            )
            pause_btn.pack(side=tk.LEFT, padx=5)

            # 30秒后自动关闭
            popup.after(30000, popup.destroy)

            popup.mainloop()
            root.destroy()

        except Exception as e:
            logger.error("显示弹窗失败: %s", e)

    def _send_system_notification(
        self,
        title: str,
        message: str,
        timeout: int = 10,
    ) -> None:
        """发送系统通知（通知栏）。

        Args:
            title: 通知标题。
            message: 通知内容。
            timeout: 通知显示时长（秒）。
        """
        try:
            notification.notify(
                title=title,
                message=message,
                app_name=self._app_name,
                timeout=timeout,
            )
            logger.debug("系统通知已发送: %s", title)
        except Exception as e:
            logger.error("发送系统通知失败: %s", e)
