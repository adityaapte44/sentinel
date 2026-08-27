import uuid

from sqlalchemy import ForeignKey, Float, String, JSON, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import UUIDMixin, TimestampMixin
from app.models.enums import DamageType
from app.db.session import Base


class Detection(Base, UUIDMixin, TimestampMixin):
    """A single detected object/damage instance within one frame, pre-aggregation into a Defect."""

    __tablename__ = "detections"

    frame_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("frames.id"), index=True)
    defect_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("defects.id"), nullable=True, index=True)

    damage_type: Mapped[DamageType] = mapped_column(SAEnum(DamageType, name="damage_type"))
    confidence: Mapped[float] = mapped_column(Float)
    bbox: Mapped[dict] = mapped_column(JSON)  # {x1,y1,x2,y2} normalized 0-1
    mask_s3_key: Mapped[str] = mapped_column(String(1000), nullable=True)  # SAM segmentation mask
    tracking_id: Mapped[str] = mapped_column(String(100), nullable=True)  # cross-frame tracker id
    measurements: Mapped[dict] = mapped_column(JSON, default=dict)  # length_mm, width_mm, area_mm2, depth_m...
    model_source: Mapped[str] = mapped_column(String(100), nullable=True)  # yolov11 / classical_cv / grounding_dino

    frame: Mapped["Frame"] = relationship(back_populates="detections")
    defect: Mapped["Defect"] = relationship(back_populates="detections")
