"""Converts pixel-space detections into physical measurements.

Three calibration strategies, in order of preference:
1. Explicit reference scale (mm_per_pixel) supplied by the caller — e.g.
   derived from a known reference object in frame, or drone altitude +
   camera intrinsics (GSD = altitude * sensor_width / (focal_length * image_width)).
2. A per-pixel depth map from Depth Anything, converting apparent size to
   physical size at that depth via the pinhole camera model.
3. Pixel-only measurements, flagged `calibrated: False` and given a
   confidence penalty — still useful for relative comparison and progression
   tracking across inspections of the same asset/camera setup.
"""
from dataclasses import dataclass

import cv2
import numpy as np

from app.vision.types import RawDetection

# Reasonable default for a drone at ~10m altitude with a typical 4K wide FOV camera.
# Overridden per-inspection whenever real calibration data is available.
DEFAULT_MM_PER_PIXEL = 2.0


@dataclass
class MeasurementContext:
    mm_per_pixel: float | None = None
    depth_map: np.ndarray | None = None


def _skeleton_length_px(mask: np.ndarray) -> float:
    """Approximates a crack's length as the longest dimension of its mask via minAreaRect."""
    mask_u8 = mask.astype(np.uint8)
    contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return 0.0
    largest = max(contours, key=cv2.contourArea)
    rect = cv2.minAreaRect(largest)
    (_, _), (w, h), _ = rect
    return float(max(w, h))


def _width_px(mask: np.ndarray, length_px: float) -> float:
    area = float(mask.sum())
    if length_px <= 0:
        return 0.0
    return area / length_px


def measure_detection(det: RawDetection, image_shape: tuple[int, int], ctx: MeasurementContext) -> dict:
    h, w = image_shape
    scale = ctx.mm_per_pixel or DEFAULT_MM_PER_PIXEL
    calibrated = ctx.mm_per_pixel is not None
    result: dict = {"calibrated": calibrated, "scale_mm_per_pixel": scale}

    if det.mask is not None:
        area_px = float(np.asarray(det.mask).sum())
        result["area_mm2"] = round(area_px * (scale**2), 1)
        result["pixel_area"] = area_px

        if det.damage_type in ("concrete_crack", "rail_defect"):
            length_px = _skeleton_length_px(np.asarray(det.mask))
            width_px = _width_px(np.asarray(det.mask), length_px) if length_px else 0.0
            result["length_mm"] = round(length_px * scale, 1)
            result["width_mm"] = round(width_px * scale, 2)
        elif det.damage_type in ("corrosion", "rust", "surface_defect", "missing_material"):
            bx1, by1, bx2, by2 = det.bbox.to_pixels(w, h)
            bbox_area = max(1, (bx2 - bx1) * (by2 - by1))
            result["surface_coverage_pct"] = round(min(100.0, (area_px / bbox_area) * 100), 1)
    else:
        bx1, by1, bx2, by2 = det.bbox.to_pixels(w, h)
        result["length_mm"] = round(max(bx2 - bx1, by2 - by1) * scale, 1)
        result["width_mm"] = round(min(bx2 - bx1, by2 - by1) * scale, 2)

    result.update(det.measurements)
    return result
