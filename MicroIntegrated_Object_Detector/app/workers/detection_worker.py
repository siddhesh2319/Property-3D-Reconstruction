"""QThread wrapper so model inference does not freeze the desktop UI."""
from __future__ import annotations

import cv2
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from app.config import get_output_dir
from app.services.detector import ObjectDetector


class DetectionWorker(QThread):
    progress_changed = Signal(int)
    preview_ready = Signal(QImage)
    detection_completed = Signal(object)
    detection_failed = Signal(str)

    def __init__(self, file_path: str, media_type: str, config: dict) -> None:
        super().__init__()
        self.file_path = file_path
        self.media_type = media_type
        self.config = config

    @staticmethod
    def _to_qimage(frame) -> QImage:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb.shape
        return QImage(rgb.data, width, height, channels * width,
                      QImage.Format.Format_RGB888).copy()

    def _preview_callback(self, frame) -> None:
        self.preview_ready.emit(self._to_qimage(frame))

    def run(self) -> None:
        try:
            detector = ObjectDetector(self.config)
            output_dir = get_output_dir(self.config)
            if self.media_type == "image":
                summary = detector.detect_image(
                    self.file_path, output_dir, preview_callback=self._preview_callback
                )
                self.progress_changed.emit(100)
            else:
                summary = detector.detect_video(
                    self.file_path, output_dir,
                    progress_callback=self.progress_changed.emit,
                    preview_callback=self._preview_callback,
                )
            self.detection_completed.emit(summary)
        except Exception as exc:  # surface a useful error in the main window
            self.detection_failed.emit(str(exc))
