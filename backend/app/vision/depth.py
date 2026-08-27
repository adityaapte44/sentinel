"""Monocular depth estimation via Depth Anything, used to convert pixel
measurements into real-world units (mm/cm) when no physical reference scale
is available in-frame. Falls back to None, in which case the measurement
service uses a configured reference scale (e.g. known object width, drone
altitude + camera FOV) or reports pixel-only measurements with a caveat.
"""
import logging

import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


class DepthAnythingEstimator:
    name = "depth_anything"

    def __init__(self, weights_path: str):
        from transformers import pipeline  # heavy import

        self.pipe = pipeline(task="depth-estimation", model=weights_path)

    def estimate(self, image: np.ndarray) -> np.ndarray:
        from PIL import Image

        pil_image = Image.fromarray(image[:, :, ::-1])
        result = self.pipe(pil_image)
        return np.array(result["depth"])


class NoOpDepthEstimator:
    name = "depth_disabled"

    def estimate(self, image: np.ndarray) -> np.ndarray | None:
        return None


def get_depth_estimator():
    if settings.ENABLE_GPU_MODELS and settings.DEPTH_ANYTHING_WEIGHTS:
        try:
            return DepthAnythingEstimator(settings.DEPTH_ANYTHING_WEIGHTS)
        except Exception:
            logger.exception("Failed to load Depth Anything, disabling depth-based measurement")
    return NoOpDepthEstimator()
