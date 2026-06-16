"""系统托盘图标模块。

使用 pystray 创建系统托盘图标，提供菜单操作。
"""

import logging
import os
import re
import sys
import threading
import tkinter as tk
from typing import Callable, Optional

import pystray
from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)


def _create_icon_image(color: str = "green", size: int = 64) -> Image.Image:
    """创建托盘图标图像。

    Args:
        color: 图标颜色（green=正常, orange=警告, red=需要休息）。
        size: 图标尺寸。

    Returns:
        PIL Image 对象。
    """
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # 颜色映射
    color_map = {
        "green": (76, 175, 80, 255),
        "orange": (255, 152, 0, 255),
        "red": (244, 67, 54, 255),
    }
    fill_color = color_map.get(color, color_map["green"])

    # 绘制圆形图标
    margin = 4
    draw.ellipse(
        [margin, margin, size - margin, size - margin],
        fill=fill_color,
    )

    # 绘制心形标识
    center_x, center_y = size // 2, size // 2
    heart_size = size // 4
    draw.text(
        (center_x - heart_size // 2, center_y - heart_size // 2),
        "♥",
        fill=(255, 255, 255, 255),
    )

    return image


class TrayIcon:
    """系统托盘图标。

    提供托盘菜单操作：查看状态、重置计时、打开设置、退出。
    """

    def __init__(
        self,
        on_reset: Optional[Callable[[], None]] = None,
        on_settings: Optional[Callable[[], None]] = None,
        on_quit: Optional[Callable[[], None]] = None,
        on_resume: Optional[Callable[[], None]] = None,
    ):
        """初始化托盘图标。

        Args:
            on_reset: 重置计时回调。
            on_settings: 打开设置回调。
            on_quit: 退出应用回调。
            on_resume: 恢复提醒回调。
        """
        self._on_reset = on_reset
        self._on_settings = on_settings
        self._on_quit = on_quit
        self._on_resume = on_resume
        self._icon: Optional[pystray.Icon] = None
        self._status_text = "健康提醒 - 运行中"
        self._current_color = "green"
        self._is_paused = False

    def start(self) -> None:
        """启动托盘图标（阻塞调用，应在主线程运行）。"""
        menu = pystray.Menu(
            pystray.MenuItem(
                lambda item: self._status_text,
                None,
                enabled=False,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("已休息，重置计时", self._handle_reset),
            pystray.MenuItem(
                "▶️ 恢复提醒",
                self._handle_resume,
                visible=lambda item: self._is_paused,
            ),
            pystray.MenuItem("设置", self._handle_settings),
            pystray.MenuItem("关于我", self._handle_about),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._handle_quit),
        )

        self._icon = pystray.Icon(
            name="health_reminder",
            icon=_create_icon_image("green"),
            title="健康提醒",
            menu=menu,
        )

        logger.info("系统托盘图标已创建")
        self._icon.run()

    def stop(self) -> None:
        """停止托盘图标。"""
        if self._icon:
            self._icon.stop()
            logger.info("系统托盘图标已停止")

    def update_status(self, work_minutes: float, threshold_minutes: int) -> None:
        """更新托盘图标状态。

        Args:
            work_minutes: 当前工作时长（分钟）。
            threshold_minutes: 工作时长阈值（分钟）。
        """
        ratio = work_minutes / threshold_minutes if threshold_minutes > 0 else 0

        if ratio >= 1.0:
            new_color = "red"
            self._status_text = f"⚠️ 已工作 {int(work_minutes)} 分钟，请休息！"
        elif ratio >= 0.75:
            new_color = "orange"
            self._status_text = f"⏰ 已工作 {int(work_minutes)} 分钟"
        else:
            new_color = "green"
            self._status_text = f"💚 已工作 {int(work_minutes)} 分钟"

        # 仅在颜色变化时更新图标
        if new_color != self._current_color and self._icon:
            self._current_color = new_color
            self._icon.icon = _create_icon_image(new_color)

    def _handle_reset(self, icon, item) -> None:
        """处理重置计时菜单项。"""
        if self._on_reset:
            self._on_reset()
        self._current_color = "green"
        if self._icon:
            self._icon.icon = _create_icon_image("green")
        self._status_text = "💚 计时已重置"

    def _handle_resume(self, icon, item) -> None:
        """处理恢复提醒菜单项。"""
        if self._on_resume:
            self._on_resume()

    def _handle_settings(self, icon, item) -> None:
        """处理打开设置菜单项。"""
        if self._on_settings:
            threading.Thread(target=self._on_settings, daemon=True).start()

    def _handle_about(self, icon, item) -> None:
        """处理关于我菜单项。"""
        threading.Thread(target=self._show_about_window, daemon=True).start()

    def _show_about_window(self) -> None:
        """显示关于窗口，展示 README.md 内容。"""
        try:
            readme_content = self._load_readme()
            readme_content = re.sub(r"\*\*(.*?)\*\*", r"\1", readme_content)
            readme_content = re.sub(
                r"- [^\*]*\*\*(.*?)\*\*", r"- \1", readme_content
            )
            readme_content = readme_content.replace("- 🎥 ", "- ")
            readme_content = readme_content.replace("- ⌨️ ", "- ")
            readme_content = readme_content.replace("- ⏰ ", "- ")
            readme_content = readme_content.replace("- 🔒 ", "- ")
            readme_content = readme_content.replace("- 💻 ", "- ")

            root = tk.Tk()
            root.withdraw()
            window = tk.Toplevel(root)
            window.title("关于 - 健康提醒工具")
            window.attributes("-topmost", True)
            window.resizable(True, True)

            # 窗口尺寸和居中
            width = 600
            height = 500
            screen_width = window.winfo_screenwidth()
            screen_height = window.winfo_screenheight()
            x = (screen_width - width) // 2
            y = (screen_height - height) // 2
            window.geometry(f"{width}x{height}+{x}+{y}")

            # 标题
            title_label = tk.Label(
                window,
                text="🧘 健康提醒工具",
                font=("", 16, "bold"),
                pady=10,
            )
            title_label.pack()

            # 滚动文本区域，禁用自动换行以保持列表对齐
            text_frame = tk.Frame(window)
            text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

            y_scroll = tk.Scrollbar(text_frame, orient=tk.VERTICAL)
            y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            x_scroll = tk.Scrollbar(text_frame, orient=tk.HORIZONTAL)
            x_scroll.pack(side=tk.BOTTOM, fill=tk.X)

            text_area = tk.Text(
                text_frame,
                wrap=tk.NONE,
                font=("Segoe UI", 10),
                padx=10,
                pady=10,
                yscrollcommand=y_scroll.set,
                xscrollcommand=x_scroll.set,
            )
            text_area.pack(fill=tk.BOTH, expand=True)
            y_scroll.config(command=text_area.yview)
            x_scroll.config(command=text_area.xview)

            text_area.insert(tk.END, readme_content)
            text_area.config(state=tk.DISABLED)

            # 关闭按钮
            close_btn = tk.Button(
                window,
                text="关闭",
                font=("", 10),
                command=window.destroy,
                width=10,
            )
            close_btn.pack(pady=(0, 10))

            window.mainloop()
            root.destroy()

        except Exception as e:
            logger.error("显示关于窗口失败: %s", e)

    def _load_readme(self) -> str:
        """加载 README.md 文件内容。

        Returns:
            README 文件内容字符串。
        """
        # 尝试多个可能的路径
        possible_paths = [
            # 开发环境：相对于包目录
            os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                "README.md",
            ),
            # PyInstaller 打包环境
            os.path.join(
                getattr(sys, "_MEIPASS", ""),
                "README.md",
            ),
            # 当前工作目录
            os.path.join(os.getcwd(), "README.md"),
        ]

        for path in possible_paths:
            if path and os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    return f.read()

        return "README.md 文件未找到。\n\n健康提醒工具 v0.1.0\n一个轻量级的桌面健康提醒工具。"

    def _handle_quit(self, icon, item) -> None:
        """处理退出菜单项。"""
        if self._on_quit:
            self._on_quit()
        self.stop()

    def set_paused(self, paused: bool) -> None:
        """设置暂停状态，更新图标和状态文本。

        Args:
            paused: 是否暂停。
        """
        self._is_paused = paused
        if paused:
            self._status_text = "⏸️ 提醒已暂停"
            self._current_color = "orange"
            if self._icon:
                self._icon.icon = _create_icon_image("orange")
                self._icon.title = "健康提醒 - 已暂停"
                self._icon.update_menu()
        else:
            self._status_text = "💚 提醒已恢复"
            self._current_color = "green"
            if self._icon:
                self._icon.icon = _create_icon_image("green")
                self._icon.title = "健康提醒"
                self._icon.update_menu()
