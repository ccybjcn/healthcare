"""设置界面模块。

使用 tkinter 创建简单的设置窗口，允许用户修改配置参数。
"""

import logging
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable, Optional

from ..config import AppConfig, save_config

logger = logging.getLogger(__name__)


class SettingsWindow:
    """设置窗口。

    使用 tkinter 提供简单的图形化设置界面。
    """

    def __init__(
        self,
        config: AppConfig,
        on_config_changed: Optional[Callable[[AppConfig], None]] = None,
    ):
        """初始化设置窗口。

        Args:
            config: 当前应用配置。
            on_config_changed: 配置变更时的回调函数。
        """
        self._config = config
        self._on_config_changed = on_config_changed
        self._root: Optional[tk.Tk] = None
        self._window: Optional[tk.Toplevel] = None

    def show(self) -> None:
        """显示设置窗口。"""
        self._root = tk.Tk()
        self._root.withdraw()
        self._window = tk.Toplevel(self._root)
        self._window.title("健康提醒 - 设置")
        self._window.geometry("420x420")
        self._window.resizable(False, False)

        # 居中显示
        self._window.update_idletasks()
        x = (self._window.winfo_screenwidth() - 420) // 2
        y = (self._window.winfo_screenheight() - 420) // 2
        self._window.geometry(f"420x420+{x}+{y}")

        self._create_widgets()
        self._window.mainloop()

    def _create_widgets(self) -> None:
        """创建界面控件。"""
        # 主框架
        main_frame = ttk.Frame(self._window, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 标题
        title_label = ttk.Label(
            main_frame,
            text="⚙️ 设置",
            font=("", 14, "bold"),
        )
        title_label.pack(pady=(0, 15))

        # 工作时长设置
        work_frame = ttk.LabelFrame(main_frame, text="工作提醒", padding=10)
        work_frame.pack(fill=tk.X, pady=5)

        ttk.Label(work_frame, text="工作时长阈值（分钟）：").grid(
            row=0, column=0, sticky=tk.W, pady=3,
        )
        self._work_duration_var = tk.IntVar(value=self._config.work_duration_minutes)
        work_spinbox = ttk.Spinbox(
            work_frame,
            from_=15,
            to=180,
            textvariable=self._work_duration_var,
            width=10,
        )
        work_spinbox.grid(row=0, column=1, sticky=tk.E, pady=3)

        ttk.Label(work_frame, text="建议休息时长（分钟）：").grid(
            row=1, column=0, sticky=tk.W, pady=3,
        )
        self._break_duration_var = tk.IntVar(value=self._config.break_duration_minutes)
        break_spinbox = ttk.Spinbox(
            work_frame,
            from_=1,
            to=30,
            textvariable=self._break_duration_var,
            width=10,
        )
        break_spinbox.grid(row=1, column=1, sticky=tk.E, pady=3)

        ttk.Label(work_frame, text="离开超时重置（分钟）：").grid(
            row=2, column=0, sticky=tk.W, pady=3,
        )
        self._away_timeout_var = tk.IntVar(value=self._config.away_timeout_minutes)
        away_spinbox = ttk.Spinbox(
            work_frame,
            from_=1,
            to=30,
            textvariable=self._away_timeout_var,
            width=10,
        )
        away_spinbox.grid(row=2, column=1, sticky=tk.E, pady=3)

        # 检测设置
        detect_frame = ttk.LabelFrame(main_frame, text="检测设置", padding=10)
        detect_frame.pack(fill=tk.X, pady=5)

        self._enable_camera_var = tk.BooleanVar(value=self._config.enable_camera)
        camera_check = ttk.Checkbutton(
            detect_frame,
            text="启用摄像头人脸检测",
            variable=self._enable_camera_var,
        )
        camera_check.grid(row=0, column=0, sticky=tk.W, pady=3)

        self._enable_input_var = tk.BooleanVar(value=self._config.enable_input_monitor)
        input_check = ttk.Checkbutton(
            detect_frame,
            text="启用键盘鼠标监控",
            variable=self._enable_input_var,
        )
        input_check.grid(row=1, column=0, sticky=tk.W, pady=3)

        ttk.Label(detect_frame, text="人脸检测间隔（秒）：").grid(
            row=2, column=0, sticky=tk.W, pady=3,
        )
        self._detection_interval_var = tk.IntVar(
            value=self._config.face_detection_interval_seconds,
        )
        interval_spinbox = ttk.Spinbox(
            detect_frame,
            from_=10,
            to=120,
            textvariable=self._detection_interval_var,
            width=10,
        )
        interval_spinbox.grid(row=2, column=1, sticky=tk.E, pady=3)

        # 状态提示标签
        self._status_label = ttk.Label(
            main_frame,
            text="",
            foreground="gray",
        )
        self._status_label.pack(fill=tk.X, pady=(10, 0))

        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))

        cancel_btn = ttk.Button(button_frame, text="取消", command=self._cancel)
        cancel_btn.pack(side=tk.RIGHT, padx=5)

        self._save_btn = ttk.Button(
            button_frame,
            text="💾 保存并应用",
            command=self._save,
        )
        self._save_btn.pack(side=tk.RIGHT, padx=5)

    def _save(self) -> None:
        """保存配置。"""
        try:
            new_config = AppConfig(
                work_duration_minutes=self._work_duration_var.get(),
                break_duration_minutes=self._break_duration_var.get(),
                face_detection_interval_seconds=self._detection_interval_var.get(),
                away_timeout_minutes=self._away_timeout_var.get(),
                enable_camera=self._enable_camera_var.get(),
                enable_input_monitor=self._enable_input_var.get(),
            )

            save_config(new_config)
            self._config = new_config

            if self._on_config_changed:
                self._on_config_changed(new_config)

            messagebox.showinfo("成功", "设置已保存并立即生效！")
            self._close()

        except Exception as e:
            logger.error("保存配置失败: %s", e)
            messagebox.showerror("错误", f"保存失败: {e}")

    def _cancel(self) -> None:
        """取消并关闭窗口。"""
        self._close()

    def _close(self) -> None:
        """关闭窗口。"""
        if self._window:
            self._window.destroy()
            self._window = None
        if self._root:
            self._root.destroy()
            self._root = None
