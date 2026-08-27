"""Shared data types passed between vision pipeline stages."""
from dataclasses import dataclass, field


@dataclass
class BBox:
    x1: float  # normalized 0-1
    y1: float
    x2: float
    y2: float

    def to_dict(self) -> dict:
        return {"x1": self.x1, "y1": self.y1, "x2": self.x2, "y2": self.y2}

    def to_pixels(self, width: int, height: int) -> tuple[int, int, int, int]:
        return (
            int(self.x1 * width),
            int(self.y1 * height),
            int(self.x2 * width),
            int(self.y2 * height),
        )


@dataclass
class RawDetection:
    damage_type: str
    confidence: float
    bbox: BBox
    model_source: str
    mask: "object | None" = None  # np.ndarray boolean mask, same size as source image, or None
    measurements: dict = field(default_factory=dict)
    tracking_id: str | None = None
