"""PySide6 desktop interface for image/video object detection."""
from __future__ import annotations

from pathlib import Path

import cv2
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap, QDesktopServices, QImage
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QProgressBar, QPushButton, QSizePolicy, QSpacerItem,
    QTextEdit, QVBoxLayout, QWidget,
)

from app.config import resource_path
from app.services.database import DatabaseManager
from app.workers.detection_worker import DetectionWorker


class MainWindow(QMainWindow):
    def __init__(self, config: dict, database: DatabaseManager) -> None:
        super().__init__()
        self.config = config
        self.database = database
        self.selected_file: str | None = None
        self.media_type: str | None = None
        self.latest_summary = None
        self.latest_preview: QImage | None = None
        self.worker: DetectionWorker | None = None

        self.setWindowTitle("Micro Integrated | AI Object Detection")
        self.setMinimumSize(980, 700)
        self.resize(1180, 820)
        self._build_ui()
        self._apply_styles()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(14)

        header = QHBoxLayout()
        logo_label = QLabel()
        logo_path = resource_path("assets/company_logo.png")
        if logo_path.exists():
            pixmap = QPixmap(str(logo_path))
            logo_label.setPixmap(pixmap.scaled(150, 78, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
        else:
            logo_label.setText("MICRO INTEGRATED")
            logo_label.setObjectName("brandFallback")
        logo_label.setMinimumWidth(160)
        header.addWidget(logo_label)

        title_box = QVBoxLayout()
        title = QLabel("AI OBJECT DETECTION")
        title.setObjectName("mainTitle")
        subtitle = QLabel("Local computer vision for images and video")
        subtitle.setObjectName("subtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addItem(QSpacerItem(20, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        model_label = QLabel(f"Model: {Path(str(self.config.get('model_path', 'yolov8n.pt'))).name}")
        model_label.setObjectName("modelPill")
        header.addWidget(model_label, alignment=Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(header)

        top_line = QFrame()
        top_line.setFrameShape(QFrame.Shape.HLine)
        top_line.setObjectName("topLine")
        root.addWidget(top_line)

        controls = QHBoxLayout()
        self.upload_image_button = QPushButton("Upload Image")
        self.upload_video_button = QPushButton("Upload Video")
        self.detect_button = QPushButton("Detect")
        self.detect_button.setObjectName("primaryButton")
        self.output_button = QPushButton("Output")
        self.send_button = QPushButton("Send to Server")
        self.send_button.setObjectName("sendButton")
        for button in (self.upload_image_button, self.upload_video_button,
                       self.detect_button, self.output_button, self.send_button):
            button.setMinimumHeight(42)
            controls.addWidget(button)
        root.addLayout(controls)

        self.file_label = QLabel("No file selected. Choose an image or video to begin.")
        self.file_label.setObjectName("fileLabel")
        self.file_label.setWordWrap(True)
        root.addWidget(self.file_label)

        content = QGridLayout()
        content.setHorizontalSpacing(16)
        content.setVerticalSpacing(12)

        preview_panel = QFrame()
        preview_panel.setObjectName("panel")
        preview_layout = QVBoxLayout(preview_panel)
        preview_layout.setContentsMargins(14, 12, 14, 14)
        preview_title = QLabel("Detection Preview")
        preview_title.setObjectName("panelTitle")
        preview_layout.addWidget(preview_title)
        self.preview_label = QLabel("Preview will appear here")
        self.preview_label.setObjectName("previewArea")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumSize(520, 410)
        self.preview_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        preview_layout.addWidget(self.preview_label, 1)
        self.result_path_label = QLabel("Annotated result: —")
        self.result_path_label.setObjectName("mutedText")
        self.result_path_label.setWordWrap(True)
        preview_layout.addWidget(self.result_path_label)

        output_panel = QFrame()
        output_panel.setObjectName("panel")
        output_layout = QVBoxLayout(output_panel)
        output_layout.setContentsMargins(14, 12, 14, 14)
        output_title = QLabel("Output Summary")
        output_title.setObjectName("panelTitle")
        output_layout.addWidget(output_title)

        metric_grid = QGridLayout()
        self.total_value = self._metric_card("Total detected", "—")
        self.unknown_value = self._metric_card("Unknown", "—")
        metric_grid.addWidget(self.total_value, 0, 0)
        metric_grid.addWidget(self.unknown_value, 0, 1)
        output_layout.addLayout(metric_grid)

        classes_label = QLabel("Object-wise count")
        classes_label.setObjectName("sectionLabel")
        output_layout.addWidget(classes_label)
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setPlaceholderText("Click Detect, then Output, to see the detection summary.")
        self.output_text.setMinimumHeight(240)
        output_layout.addWidget(self.output_text, 1)

        hint = QLabel(
            "Unknown count is based on the configured class allow-list. "
            "It is not open-set recognition."
        )
        hint.setObjectName("hintText")
        hint.setWordWrap(True)
        output_layout.addWidget(hint)

        content.addWidget(preview_panel, 0, 0)
        content.addWidget(output_panel, 0, 1)
        content.setColumnStretch(0, 3)
        content.setColumnStretch(1, 2)
        root.addLayout(content, 1)

        footer = QHBoxLayout()
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("statusLabel")
        footer.addWidget(self.status_label)
        footer.addItem(QSpacerItem(20, 10, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(220)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        footer.addWidget(self.progress_bar)
        root.addLayout(footer)

        self.upload_image_button.clicked.connect(self._select_image)
        self.upload_video_button.clicked.connect(self._select_video)
        self.detect_button.clicked.connect(self._start_detection)
        self.output_button.clicked.connect(self._show_output)
        self.send_button.clicked.connect(self._save_to_local_database)

    def _metric_card(self, label: str, value: str) -> QFrame:
        frame = QFrame()
        frame.setObjectName("metricCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(10, 8, 10, 8)
        name_label = QLabel(label)
        name_label.setObjectName("metricLabel")
        value_label = QLabel(value)
        value_label.setObjectName("metricValue")
        layout.addWidget(name_label)
        layout.addWidget(value_label)
        frame.value_label = value_label  # retain a convenient reference for updates
        return frame

    def _apply_styles(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #f4f7fb; color: #172033; font-family: 'Segoe UI'; font-size: 10pt; }
            #mainTitle { font-size: 19pt; font-weight: 800; color: #10223d; letter-spacing: 1px; }
            #subtitle, #mutedText, #hintText { color: #6b7890; }
            #brandFallback { color: #059bb8; font-size: 15pt; font-weight: 800; }
            #modelPill { background: #e5f5f8; color: #087e98; border-radius: 13px; padding: 8px 13px; font-weight: 700; }
            #topLine { color: #dce4ed; background: #dce4ed; max-height: 1px; }
            QPushButton { background: white; color: #1e2d44; border: 1px solid #d5deea; border-radius: 8px; padding: 9px 15px; font-weight: 650; }
            QPushButton:hover { background: #eef7fa; border-color: #0c9bb7; }
            QPushButton:disabled { color: #9da8b7; background: #e9edf2; }
            #primaryButton { color: white; background: #079bb6; border: 1px solid #079bb6; }
            #primaryButton:hover { background: #087e98; }
            #sendButton { color: white; background: #263e5d; border: 1px solid #263e5d; }
            #sendButton:hover { background: #1c304a; }
            #fileLabel { background: white; border: 1px solid #dce4ed; border-radius: 8px; padding: 9px 12px; color: #52627a; }
            #panel { background: white; border: 1px solid #e0e7ef; border-radius: 12px; }
            #panelTitle { font-size: 12pt; font-weight: 750; color: #20334f; padding-bottom: 3px; }
            #previewArea { background: #edf2f7; border: 1px dashed #cbd6e2; border-radius: 8px; color: #8190a3; }
            #metricCard { background: #f5f9fc; border: 1px solid #e1eaf1; border-radius: 8px; }
            #metricLabel { color: #718097; font-size: 9pt; }
            #metricValue { color: #132b49; font-size: 19pt; font-weight: 800; }
            #sectionLabel { color: #42546c; font-weight: 700; padding-top: 5px; }
            QTextEdit { border: 1px solid #dce4ed; border-radius: 8px; background: #fbfcfe; padding: 8px; color: #24354d; }
            #hintText { font-size: 8pt; }
            #statusLabel { color: #607189; font-weight: 650; }
            QProgressBar { border: 1px solid #d9e2eb; border-radius: 6px; background: white; text-align: center; color: #34445b; min-height: 18px; }
            QProgressBar::chunk { background: #12a2bb; border-radius: 5px; }
        """)

    def _select_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if file_path:
            self._set_selected_file(file_path, "image")
            image = cv2.imread(file_path)
            if image is not None:
                self._set_preview(self._frame_to_qimage(image))

    def _select_video(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Video", "", "Videos (*.mp4 *.avi *.mov *.mkv *.wmv)"
        )
        if file_path:
            self._set_selected_file(file_path, "video")
            capture = cv2.VideoCapture(file_path)
            ok, frame = capture.read()
            capture.release()
            if ok:
                self._set_preview(self._frame_to_qimage(frame))

    def _set_selected_file(self, file_path: str, media_type: str) -> None:
        self.selected_file = file_path
        self.media_type = media_type
        self.latest_summary = None
        self.latest_preview = None
        self.file_label.setText(f"Selected {media_type}: {file_path}")
        self.result_path_label.setText("Annotated result: —")
        self.output_text.clear()
        self.total_value.value_label.setText("—")
        self.unknown_value.value_label.setText("—")
        self.status_label.setText("File ready for detection")
        self.progress_bar.setValue(0)

    @staticmethod
    def _frame_to_qimage(frame) -> QImage:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb.shape
        return QImage(rgb.data, width, height, channels * width,
                      QImage.Format.Format_RGB888).copy()

    def _set_preview(self, image: QImage) -> None:
        self.latest_preview = image
        if image.isNull():
            return
        pixmap = QPixmap.fromImage(image)
        self.preview_label.setPixmap(
            pixmap.scaled(self.preview_label.size(), Qt.AspectRatioMode.KeepAspectRatio,
                          Qt.TransformationMode.SmoothTransformation)
        )

    def resizeEvent(self, event) -> None:  # keep preview fitted when window resizes
        super().resizeEvent(event)
        if self.latest_preview is not None:
            self._set_preview(self.latest_preview)

    def _start_detection(self) -> None:
        if not self.selected_file or not self.media_type:
            QMessageBox.information(self, "Select a file", "Upload an image or video first.")
            return
        if self.worker and self.worker.isRunning():
            return

        self.latest_summary = None
        self.progress_bar.setValue(0)
        self.status_label.setText("Loading local model and running inference…")
        self._set_busy(True)
        self.worker = DetectionWorker(self.selected_file, self.media_type, self.config)
        self.worker.progress_changed.connect(self.progress_bar.setValue)
        self.worker.preview_ready.connect(self._set_preview)
        self.worker.detection_completed.connect(self._on_detection_completed)
        self.worker.detection_failed.connect(self._on_detection_failed)
        self.worker.start()

    def _set_busy(self, busy: bool) -> None:
        self.upload_image_button.setDisabled(busy)
        self.upload_video_button.setDisabled(busy)
        self.detect_button.setDisabled(busy)
        self.output_button.setDisabled(busy)
        self.send_button.setDisabled(busy)

    def _on_detection_completed(self, summary) -> None:
        self.latest_summary = summary
        self._set_busy(False)
        self.status_label.setText("Detection completed")
        self.progress_bar.setValue(100)
        self._show_output()
        self.result_path_label.setText(f"Annotated result: {summary.output_path}")
        QMessageBox.information(
            self, "Detection completed",
            f"Processed {summary.frames_processed:,} frame(s).\n"
            f"Detected {summary.total_objects:,} object instance(s).\n\n"
            f"Saved result to:\n{summary.output_path}",
        )

    def _on_detection_failed(self, message: str) -> None:
        self._set_busy(False)
        self.status_label.setText("Detection failed")
        QMessageBox.critical(self, "Detection error", message)

    def _show_output(self) -> None:
        summary = self.latest_summary
        if summary is None:
            self.output_text.setPlainText("No completed detection is available. Select a file and click Detect.")
            return
        self.total_value.value_label.setText(f"{summary.total_objects:,}")
        self.unknown_value.value_label.setText(f"{summary.unknown_count:,}")
        lines = [f"Media type: {summary.media_type.title()}",
                 f"Frames processed: {summary.frames_processed:,}",
                 f"Model: {summary.model_name}", "", "Object-wise count:"]
        if summary.object_counts:
            lines.extend(f"  • {name}: {count:,}" for name, count in summary.object_counts.items())
        else:
            lines.append("  No known classes detected")
        lines.append(f"  • Unknown: {summary.unknown_count:,}")
        lines.append("")
        lines.append(f"Total detections: {summary.total_objects:,}")
        if summary.average_confidence is not None:
            lines.append(f"Average confidence: {summary.average_confidence:.3f}")
        lines.extend(["", f"Annotated file: {summary.output_path}"])
        self.output_text.setPlainText("\n".join(lines))

    def _save_to_local_database(self) -> None:
        if self.latest_summary is None or not self.selected_file:
            QMessageBox.information(self, "Nothing to save", "Run detection before saving a result.")
            return
        try:
            record_id = self.database.save_detection(
                file_name=Path(self.selected_file).name,
                media_type=self.latest_summary.media_type,
                object_counts=self.latest_summary.object_counts,
                total_objects=self.latest_summary.total_objects,
                unknown_objects=self.latest_summary.unknown_count,
                output_path=self.latest_summary.output_path,
                model_name=self.latest_summary.model_name,
                average_confidence=self.latest_summary.average_confidence,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Database error", f"Could not save detection record:\n{exc}")
            return

        QMessageBox.information(
            self, "Saved locally",
            f"Detection record #{record_id} was saved to the local SQLite database.\n\n"
            f"Database: {self.database.database_path}\n\n"
            "No remote server endpoint was supplied in the task brief, so this button persists locally.",
        )

