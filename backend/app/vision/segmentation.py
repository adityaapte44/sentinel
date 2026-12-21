"""Segmentation adapters.

`SamSegmenter` wraps Meta's Segment Anything Model, prompted with the boxes
from the detection stage, for pixel-accurate defect masks (used for area /
coverage measurement). `ClassicalSegmenter` falls back to the mask already
produced by the classical detector's contour, or a GrabCut refinement of the
detection bounding box when no contour mask exists.
"""
import logging

import cv2
import numpy as np

from app.core.config import settings
from app.vision.types import RawDetection

logger = logging.getLogger(__name__)


class ClassicalSegmenter:
    name = "classical_grabcut"

    def segment(self, image: np.ndarray, detections: list[RawDetection]) -> list[RawDetection]:
        h, w = image.shape[:2]
        for det in detections:
            if det.mask is not None:
                continue
            x1, y1, x2, y2 = det.bbox.to_pixels(w, h)
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            if x2 - x1 < 4 or y2 - y1 < 4:
                continue
            # Only the box and its surroundings matter; running on the full frame
            # takes seconds per detection.
            pad = min(max(10, (x2 - x1) // 10, (y2 - y1) // 10), 64)
            left, top = max(0, x1 - pad), max(0, y1 - pad)
            region = image[top:min(h, y2 + pad), left:min(w, x2 + pad)].copy()
            try:
                mask = np.zeros(region.shape[:2], np.uint8)
                bgd_model = np.zeros((1, 65), np.float64)
                fgd_model = np.zeros((1, 65), np.float64)
                rect = (x1 - left, y1 - top, x2 - x1, y2 - y1)
                cv2.grabCut(region, mask, rect, bgd_model, fgd_model, 3, cv2.GC_INIT_WITH_RECT)
                binary_mask = np.zeros((h, w), bool)
                binary_mask[top:top + region.shape[0], left:left + region.shape[1]] = (
                    (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
                )
                det.mask = binary_mask
            except cv2.error:
                logger.warning("GrabCut failed for detection bbox, keeping box-only region")
        return detections


class SamSegmenter:
    """Segment Anything Model, box-prompted per detection for pixel-accurate masks."""

    name = "sam"

    def __init__(self, checkpoint_path: str):
        from segment_anything import sam_model_registry, SamPredictor  # heavy import

        model_type = "vit_h" if "vit_h" in checkpoint_path else "vit_b"
        sam = sam_model_registry[model_type](checkpoint=checkpoint_path)
        self.predictor = SamPredictor(sam)

    def segment(self, image: np.ndarray, detections: list[RawDetection]) -> list[RawDetection]:
        h, w = image.shape[:2]
        self.predictor.set_image(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        for det in detections:
            x1, y1, x2, y2 = det.bbox.to_pixels(w, h)
            box = np.array([x1, y1, x2, y2])
            masks, scores, _ = self.predictor.predict(box=box, multimask_output=True)
            det.mask = masks[int(np.argmax(scores))]
        return detections


def get_segmenter():
    if settings.ENABLE_GPU_MODELS and settings.SAM_CHECKPOINT_PATH:
        try:
            return SamSegmenter(settings.SAM_CHECKPOINT_PATH)
        except Exception:
            logger.exception("Failed to load SAM checkpoint, falling back to classical segmenter")
    return ClassicalSegmenter()
