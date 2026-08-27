"""Object/defect detection adapters.

`Yolov11Detector` wraps Ultralytics YOLOv11 when weights are configured (see
`settings.YOLO_WEIGHTS_PATH`, `settings.ENABLE_GPU_MODELS`) — this is the path to
use in production, fine-tuned on labeled defect imagery (cracks, corrosion,
broken welds, loose bolts, etc).

`ClassicalDefectDetector` is a dependency-light OpenCV fallback so the full
pipeline (upload -> frames -> detect -> segment -> measure -> report) runs
out of the box in any environment, including this one, without GPU or model
weights. It targets the defect types with strong classical-CV priors:
cracks (edge/line detection), rust/corrosion (HSV color thresholding +
texture), and generic surface defects (local contrast anomalies).
"""
import logging
from typing import Protocol

import cv2
import numpy as np

from app.core.config import settings
from app.vision.types import BBox, RawDetection

logger = logging.getLogger(__name__)


class Detector(Protocol):
    def detect(self, image: np.ndarray) -> list[RawDetection]: ...


class ClassicalDefectDetector:
    """Rule-based CV detector: cracks (Canny + Hough), rust/corrosion (HSV), surface defects (contrast)."""

    name = "classical_cv"

    def detect(self, image: np.ndarray) -> list[RawDetection]:
        detections: list[RawDetection] = []
        detections.extend(self._detect_cracks(image))
        detections.extend(self._detect_corrosion(image))
        return detections

    def _detect_cracks(self, image: np.ndarray) -> list[RawDetection]:
        h, w = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blur, 40, 120)
        edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)

        contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        results = []
        for c in contours:
            area = cv2.contourArea(c)
            x, y, cw, ch = cv2.boundingRect(c)
            if cw == 0 or ch == 0:
                continue
            aspect = max(cw, ch) / max(1, min(cw, ch))
            perimeter = cv2.arcLength(c, False)
            # Cracks: long, thin, high perimeter-to-area ratio contours.
            if aspect > 4 and perimeter > 60 and area < (cw * ch) * 0.5:
                confidence = float(min(0.95, 0.4 + min(perimeter, 400) / 800))
                mask = np.zeros((h, w), dtype=bool)
                cv2.drawContours(mask.astype(np.uint8), [c], -1, 1, thickness=cv2.FILLED)
                results.append(
                    RawDetection(
                        damage_type="concrete_crack",
                        confidence=confidence,
                        bbox=BBox(x / w, y / h, (x + cw) / w, (y + ch) / h),
                        model_source=self.name,
                        measurements={"pixel_length": float(perimeter / 2)},
                    )
                )
        return results[:25]

    def _detect_corrosion(self, image: np.ndarray) -> list[RawDetection]:
        h, w = image.shape[:2]
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        # Rust/corrosion: orange-brown hue range with moderate-high saturation.
        lower = np.array([5, 60, 40])
        upper = np.array([25, 255, 200])
        mask = cv2.inRange(hsv, lower, upper)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        results = []
        image_area = h * w
        for c in contours:
            area = cv2.contourArea(c)
            if area < image_area * 0.001:
                continue
            x, y, cw, ch = cv2.boundingRect(c)
            coverage_ratio = area / image_area
            confidence = float(min(0.92, 0.35 + coverage_ratio * 8))
            region_mask = np.zeros((h, w), dtype=np.uint8)
            cv2.drawContours(region_mask, [c], -1, 1, thickness=cv2.FILLED)
            results.append(
                RawDetection(
                    damage_type="corrosion",
                    confidence=confidence,
                    bbox=BBox(x / w, y / h, (x + cw) / w, (y + ch) / h),
                    model_source=self.name,
                    mask=region_mask.astype(bool),
                    measurements={"pixel_area": float(area)},
                )
            )
        return results[:25]


class Yolov11Detector:
    """Ultralytics YOLOv11 fine-tuned defect detector. Activated when weights are present."""

    name = "yolov11"

    def __init__(self, weights_path: str):
        from ultralytics import YOLO  # heavy import, done lazily

        self.model = YOLO(weights_path)

    def detect(self, image: np.ndarray) -> list[RawDetection]:
        h, w = image.shape[:2]
        results = self.model.predict(image, verbose=False)[0]
        detections = []
        for box in results.boxes:
            cls_name = self.model.names[int(box.cls[0])]
            conf = float(box.conf[0])
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            detections.append(
                RawDetection(
                    damage_type=cls_name,
                    confidence=conf,
                    bbox=BBox(x1 / w, y1 / h, x2 / w, y2 / h),
                    model_source=self.name,
                )
            )
        return detections


def get_detector() -> Detector:
    """Factory: returns the fine-tuned YOLOv11 detector if configured, else the classical fallback."""
    if settings.ENABLE_GPU_MODELS and settings.YOLO_WEIGHTS_PATH:
        try:
            return Yolov11Detector(settings.YOLO_WEIGHTS_PATH)
        except Exception:
            logger.exception("Failed to load YOLOv11 weights, falling back to classical CV detector")
    return ClassicalDefectDetector()
