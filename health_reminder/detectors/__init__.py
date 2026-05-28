"""检测模块。

提供人脸检测和输入设备监控功能。
"""

from .face_detector import FaceDetector
from .input_monitor import InputMonitor

__all__ = ["FaceDetector", "InputMonitor"]
