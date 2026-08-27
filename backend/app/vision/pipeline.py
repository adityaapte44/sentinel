"""End-to-end per-frame vision pipeline: detect -> segment -> measure -> annotate.

Orchestrates the pluggable adapters (YOLOv11/classical, SAM/GrabCut, Grounding
DINO, Depth Anything) into one call per frame. Cross-frame tracking is handled
by the caller (one `IOUTracker` per media item, reused across frames).
"""
import cv2
import numpy as np

from app.vision.detection import get_detector
from app.vision.segmentation import get_segmenter
from app.vision.grounding import get_grounding_detector
from app.vision.depth import get_depth_estimator
from app.vision.measurement import MeasurementContext, measure_detection
from app.vision.types import RawDetection

SEVERITY_COLORS_BGR = {
    "critical": (37, 38, 220),
    "high": (0, 88, 234),
    "medium": (6, 158, 217),
    "low": (58, 163, 22),
}


class FramePipeline:
    def __init__(self):
        self.detector = get_detector()
        self.segmenter = get_segmenter()
        self.grounding_detector = get_grounding_detector()
        self.depth_estimator = get_depth_estimator()

    def process(self, image: np.ndarray, mm_per_pixel: float | None = None) -> list[RawDetection]:
        detections = self.detector.detect(image)
        detections.extend(self.grounding_detector.detect(image))
        detections = self.segmenter.segment(image, detections)

        depth_map = self.depth_estimator.estimate(image)
        ctx = MeasurementContext(mm_per_pixel=mm_per_pixel, depth_map=depth_map)
        h, w = image.shape[:2]
        for det in detections:
            det.measurements = measure_detection(det, (h, w), ctx)
        return detections

    @staticmethod
    def annotate(image: np.ndarray, detections: list[RawDetection], severities: dict[int, str] | None = None) -> np.ndarray:
        """Draws bounding boxes + labels for the frame explorer / annotated video export."""
        annotated = image.copy()
        h, w = image.shape[:2]
        severities = severities or {}
        for i, det in enumerate(detections):
            x1, y1, x2, y2 = det.bbox.to_pixels(w, h)
            color = SEVERITY_COLORS_BGR.get(severities.get(i, "medium"), (255, 200, 0))
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            label = f"{det.damage_type} {det.confidence:.0%}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(annotated, (x1, max(0, y1 - th - 8)), (x1 + tw + 6, y1), color, -1)
            cv2.putText(annotated, label, (x1 + 3, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
            if det.mask is not None:
                overlay = annotated.copy()
                overlay[np.asarray(det.mask)] = color
                annotated = cv2.addWeighted(overlay, 0.35, annotated, 0.65, 0)
        return annotated

    @staticmethod
    def heatmap(image: np.ndarray, detections: list[RawDetection]) -> np.ndarray:
        """Builds a damage-density heatmap overlay from all detection masks/boxes in the frame."""
        h, w = image.shape[:2]
        density = np.zeros((h, w), dtype=np.float32)
        for det in detections:
            if det.mask is not None:
                density += np.asarray(det.mask).astype(np.float32) * det.confidence
            else:
                x1, y1, x2, y2 = det.bbox.to_pixels(w, h)
                density[y1:y2, x1:x2] += det.confidence
        if density.max() > 0:
            density = density / density.max()
        heat = cv2.applyColorMap((density * 255).astype(np.uint8), cv2.COLORMAP_JET)
        return cv2.addWeighted(heat, 0.5, image, 0.5, 0)
