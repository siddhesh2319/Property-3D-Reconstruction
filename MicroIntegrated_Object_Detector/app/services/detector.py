"""Local YOLO object detection for still images and video frames.

No remote inference endpoint is used. Inference is executed by the installed
Ultralytics model on the user's machine.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

import cv2
import numpy as np

from app.config import resolve_model_path


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    xyxy: tuple[int, int, int, int]
    is_unknown: bool = False


@dataclass
class DetectionSummary:
    object_counts: dict[str, int]
    unknown_count: int
    total_objects: int
    output_path: str
    media_type: str
    model_name: str
    average_confidence: float | None
    frames_processed: int = 1


class ObjectDetector:
    """Thin, testable adapter around the local Ultralytics YOLO model."""

    def __init__(self, config: dict) -> None:
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "Ultralytics is not installed. Run: pip install -r requirements.txt"
            ) from exc

        configured = str(config.get("model_path", "yolov8n.pt"))
        self.model_path = resolve_model_path(configured)
        self.confidence = float(config.get("confidence", 0.25))
        self.image_size = int(config.get("image_size", 640))
        self.video_preview_interval = max(1, int(config.get("video_preview_interval", 12)))
        self.known_classes = {name.casefold() for name in config.get("known_classes", [])}

        try:
            self.model = YOLO(self.model_path)
        except Exception as exc:
            raise RuntimeError(
                f"Could not load model '{self.model_path}'. Confirm the .pt file exists "
                "and is compatible with Ultralytics."
            ) from exc
        self.model_name = Path(self.model_path).name
        self.class_names = self._normalize_names(self.model.names)

    @staticmethod
    def _normalize_names(names) -> dict[int, str]:
        if isinstance(names, dict):
            return {int(key): str(value) for key, value in names.items()}
        return {index: str(value) for index, value in enumerate(names)}

    def _extract_detections(self, result) -> list[Detection]:
        detections: list[Detection] = []
        boxes = getattr(result, "boxes", None)
        if boxes is None:
            return detections

        for box in boxes:
            try:
                class_id = int(box.cls[0].item())
                confidence = float(box.conf[0].item())
                coordinates = box.xyxy[0].detach().cpu().numpy().tolist()
                x1, y1, x2, y2 = (int(round(value)) for value in coordinates)
            except (AttributeError, IndexError, TypeError, ValueError):
                continue

            label = self.class_names.get(class_id, f"class_{class_id}")
            # The model is a closed-set detector. An item is counted as unknown
            # only when it falls outside the configured accepted class list, or
            # when the trained model itself has an explicit 'unknown' class.
            explicit_unknown = label.casefold() in {"unknown", "unidentified"}
            not_in_allow_list = bool(self.known_classes) and label.casefold() not in self.known_classes
            is_unknown = explicit_unknown or not_in_allow_list
            detections.append(
                Detection(label=label, confidence=confidence,
                          xyxy=(x1, y1, x2, y2), is_unknown=is_unknown)
            )
        return detections

    @staticmethod
    def _annotate(frame: np.ndarray, detections: Iterable[Detection]) -> np.ndarray:
        annotated = frame.copy()
        for item in detections:
            x1, y1, x2, y2 = item.xyxy
            color = (0, 165, 255) if item.is_unknown else (30, 180, 70)
            shown_label = "Unknown" if item.is_unknown else item.label
            text = f"{shown_label} {item.confidence:.2f}"
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            (text_width, text_height), baseline = cv2.getTextSize(
                text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2
            )
            top = max(0, y1 - text_height - baseline - 6)
            cv2.rectangle(annotated, (x1, top), (x1 + text_width + 6, y1), color, -1)
            cv2.putText(annotated, text, (x1 + 3, max(text_height, y1 - baseline - 3)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2,
                        cv2.LINE_AA)
        return annotated

    @staticmethod
    def _aggregate(counter: Counter, unknown: int, detections: list[Detection]):
        for detection in detections:
            if detection.is_unknown:
                unknown += 1
            else:
                counter[detection.label] += 1
        return unknown

    @staticmethod
    def _save_image(image: np.ndarray, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(path), image):
            raise RuntimeError(f"Could not write the annotated image to: {path}")

    def detect_image(self, image_path: str | Path, output_dir: str | Path,
                     preview_callback: Callable[[np.ndarray], None] | None = None) -> DetectionSummary:
        source = Path(image_path)
        image = cv2.imread(str(source))
        if image is None:
            raise RuntimeError(f"The selected image could not be opened: {source}")

        results = self.model.predict(source=image, conf=self.confidence,
                                     imgsz=self.image_size, verbose=False)
        if not results:
            raise RuntimeError("The model returned no result for this image.")
        detections = self._extract_detections(results[0])
        annotated = self._annotate(image, detections)
        output_path = Path(output_dir) / f"{source.stem}_detected.jpg"
        self._save_image(annotated, output_path)
        if preview_callback:
            preview_callback(annotated)

        counts: Counter = Counter()
        unknown_count = self._aggregate(counts, 0, detections)
        confidences = [item.confidence for item in detections]
        return DetectionSummary(
            object_counts=dict(sorted(counts.items())),
            unknown_count=unknown_count,
            total_objects=len(detections),
            output_path=str(output_path),
            media_type="image",
            model_name=self.model_name,
            average_confidence=(sum(confidences) / len(confidences)) if confidences else None,
            frames_processed=1,
        )

    def detect_video(self, video_path: str | Path, output_dir: str | Path,
                     progress_callback: Callable[[int], None] | None = None,
                     preview_callback: Callable[[np.ndarray], None] | None = None) -> DetectionSummary:
        source = Path(video_path)
        capture = cv2.VideoCapture(str(source))
        if not capture.isOpened():
            capture.release()
            raise RuntimeError(f"The selected video could not be opened: {source}")

        fps = float(capture.get(cv2.CAP_PROP_FPS))
        if not np.isfinite(fps) or fps <= 0:
            fps = 25.0
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if width <= 0 or height <= 0:
            capture.release()
            raise RuntimeError("The video has invalid frame dimensions.")

        output_path = Path(output_dir) / f"{source.stem}_detected.mp4"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
        if not writer.isOpened():
            capture.release()
            raise RuntimeError("Could not create the output video. Check write permissions/codecs.")

        counts: Counter = Counter()
        unknown_count = 0
        confidence_sum = 0.0
        detections_total = 0
        frame_index = 0
        try:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                result_list = self.model.predict(source=frame, conf=self.confidence,
                                                 imgsz=self.image_size, verbose=False)
                detections = self._extract_detections(result_list[0]) if result_list else []
                unknown_count = self._aggregate(counts, unknown_count, detections)
                confidence_sum += sum(item.confidence for item in detections)
                detections_total += len(detections)
                annotated = self._annotate(frame, detections)
                writer.write(annotated)

                if preview_callback and frame_index % self.video_preview_interval == 0:
                    preview_callback(annotated)
                frame_index += 1
                if progress_callback and frame_total > 0:
                    progress_callback(min(99, int(frame_index * 100 / frame_total)))
        finally:
            capture.release()
            writer.release()

        if frame_index == 0:
            raise RuntimeError("No readable frames were found in the selected video.")
        if progress_callback:
            progress_callback(100)
        return DetectionSummary(
            object_counts=dict(sorted(counts.items())),
            unknown_count=unknown_count,
            total_objects=detections_total,
            output_path=str(output_path),
            media_type="video",
            model_name=self.model_name,
            average_confidence=(confidence_sum / detections_total) if detections_total else None,
            frames_processed=frame_index,
        )
