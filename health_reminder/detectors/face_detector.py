"""人脸检测模块。

使用 OpenCV Haar Cascade 分类器进行人脸检测，
判断用户是否在电脑前。所有图像仅在内存中处理，不存储。
"""

import logging
import threading
import time
from typing import Optional

import cv2

logger = logging.getLogger(__name__)


class FaceDetector:
    """人脸检测器。

    定期捕获摄像头帧并检测人脸，判断用户是否在电脑前。
    """

    def __init__(self, detection_interval: int = 30, camera_index: int = 0):
        """初始化人脸检测器。

        Args:
            detection_interval: 检测间隔（秒）。
            camera_index: 摄像头索引。
        """
        self._detection_interval = detection_interval
        self._camera_index = camera_index
        self._is_running = False
        self._thread: Optional[threading.Thread] = None
        self._face_detected = False
        self._last_detection_time: Optional[float] = None
        self._lock = threading.Lock()
        self._stop_event = threading.Event()

        # 加载 Haar Cascade 分类器
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._face_cascade = cv2.CascadeClassifier(cascade_path)

        if self._face_cascade.empty():
            logger.error("无法加载人脸检测分类器: %s", cascade_path)
            raise RuntimeError("无法加载人脸检测分类器")

    @property
    def is_face_detected(self) -> bool:
        """是否检测到人脸。"""
        with self._lock:
            return self._face_detected

    @property
    def last_detection_time(self) -> Optional[float]:
        """最后一次检测到人脸的时间戳。"""
        with self._lock:
            return self._last_detection_time

    def start(self) -> None:
        """启动人脸检测后台线程。"""
        if self._is_running:
            return

        self._is_running = True
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._detection_loop,
            name="FaceDetector",
            daemon=True,
        )
        self._thread.start()
        logger.info("人脸检测已启动，间隔: %d秒", self._detection_interval)

    def stop(self) -> None:
        """停止人脸检测。"""
        self._is_running = False
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        logger.info("人脸检测已停止")

    def update_interval(self, interval_seconds: int) -> None:
        """动态更新检测间隔（立即生效）。

        Args:
            interval_seconds: 新的检测间隔（秒）。
        """
        self._detection_interval = interval_seconds
        logger.info("人脸检测间隔已更新为: %d秒", interval_seconds)

    def detect_once(self) -> bool:
        """执行一次人脸检测。

        Returns:
            是否检测到人脸。
        """
        cap = None
        try:
            cap = cv2.VideoCapture(self._camera_index)
            if not cap.isOpened():
                logger.warning("无法打开摄像头 %d", self._camera_index)
                return False

            ret, frame = cap.read()
            if not ret or frame is None:
                logger.warning("无法读取摄像头帧")
                return False

            # 转为灰度图以提高检测效率
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # 检测人脸
            faces = self._face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30),
            )

            detected = len(faces) > 0

            with self._lock:
                self._face_detected = detected
                if detected:
                    self._last_detection_time = time.time()

            return detected

        except Exception as e:
            logger.error("人脸检测出错: %s", e)
            return False
        finally:
            if cap is not None:
                cap.release()
            # 确保帧数据被清除，保护隐私
            frame = None  # noqa: F841
            gray = None  # noqa: F841

    def _detection_loop(self) -> None:
        """人脸检测循环（后台线程）。"""
        while self._is_running and not self._stop_event.is_set():
            self.detect_once()
            self._stop_event.wait(timeout=self._detection_interval)
