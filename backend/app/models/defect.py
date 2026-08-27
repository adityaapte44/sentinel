import uuid

from sqlalchemy import ForeignKey, Float, String, JSON, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import UUIDMixin, TimestampMixin
from app.models.enums import DamageType, Severity, DefectStatus
from app.db.session import Base


class Defect(Base, UUIDMixin, TimestampMixin):
    """An aggregated, tracked defect/damage finding for an asset, produced by the AI agent pipeline."""

    __tablename__ = "defects"

    inspection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("inspections.id"), index=True)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("assets.id"), index=True)

    damage_type: Mapped[DamageType] = mapped_column(SAEnum(DamageType, name="damage_type_defect"))
    severity: Mapped[Severity] = mapped_column(SAEnum(Severity, name="severity"))
    status: Mapped[DefectStatus] = mapped_column(SAEnum(DefectStatus, name="defect_status"), default=DefectStatus.OPEN)

    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(String(4000), nullable=True)
    recommended_action: Mapped[str] = mapped_column(String(2000), nullable=True)
    compliance_notes: Mapped[str] = mapped_column(String(2000), nullable=True)
    estimated_repair_cost_usd: Mapped[float] = mapped_column(Float, nullable=True)
    priority_rank: Mapped[int] = mapped_column(nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=True)

    measurements: Mapped[dict] = mapped_column(JSON, default=dict)
    location: Mapped[dict] = mapped_column(JSON, default=dict)  # {lat, lng, frame_id, bbox}
    progression: Mapped[list] = mapped_column(JSON, default=list)  # history across inspections for trend tracking

    representative_frame_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("frames.id"), nullable=True)

    inspection: Mapped["Inspection"] = relationship(back_populates="defects")
    detections: Mapped[list["Detection"]] = relationship(back_populates="defect")
