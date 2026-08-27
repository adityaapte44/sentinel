"""Open-vocabulary detection via Grounding DINO.

Used to extend coverage beyond the classical detector's crack/corrosion priors
to prompt-defined damage classes (e.g. "broken weld", "loose bolt", "electrical
hotspot", "missing bolt cap") without needing a class-specific fine-tune. Falls
back to a no-op when weights aren't configured — those damage types then rely
on the Vision Agent's multimodal reasoning over the raw frame instead (see
app/agents/vision_agent.py), which still produces usable, lower-precision
findings.
"""
import logging

import numpy as np

from app.core.config import settings
from app.vision.types import BBox, RawDetection

logger = logging.getLogger(__name__)

OPEN_VOCAB_PROMPTS = [
    "broken weld",
    "loose bolt",
    "missing bolt",
    "electrical hotspot",
    "water leak",
    "water stain",
    "spalling concrete",
    "exposed rebar",
    "damaged solar panel",
    "roof damage",
    "rail defect",
]


class GroundingDinoDetector:
    name = "grounding_dino"

    def __init__(self, config_path: str, weights_path: str):
        from groundingdino.util.inference import load_model  # heavy import

        self.model = load_model(config_path, weights_path)

    def detect(self, image: np.ndarray, prompts: list[str] | None = None) -> list[RawDetection]:
        from groundingdino.util.inference import predict  # heavy import

        h, w = image.shape[:2]
        caption = " . ".join(prompts or OPEN_VOCAB_PROMPTS)
        boxes, logits, phrases = predict(
            model=self.model, image=image, caption=caption, box_threshold=0.35, text_threshold=0.25
        )
        detections = []
        for box, score, phrase in zip(boxes, logits, phrases):
            cx, cy, bw, bh = box.tolist()
            detections.append(
                RawDetection(
                    damage_type=phrase.replace(" ", "_"),
                    confidence=float(score),
                    bbox=BBox(cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2),
                    model_source=self.name,
                )
            )
        return detections


class NoOpGroundingDetector:
    name = "grounding_disabled"

    def detect(self, image: np.ndarray, prompts: list[str] | None = None) -> list[RawDetection]:
        return []


def get_grounding_detector():
    if settings.ENABLE_GPU_MODELS and settings.GROUNDING_DINO_WEIGHTS and settings.GROUNDING_DINO_CONFIG:
        try:
            return GroundingDinoDetector(settings.GROUNDING_DINO_CONFIG, settings.GROUNDING_DINO_WEIGHTS)
        except Exception:
            logger.exception("Failed to load Grounding DINO, disabling open-vocabulary detection")
    return NoOpGroundingDetector()
