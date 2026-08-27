import uuid

from sqlalchemy import ForeignKey, Float, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import UUIDMixin, TimestampMixin
from app.db.session import Base


class Frame(Base, UUIDMixin, TimestampMixin):
    """A single extracted frame (or the photo itself) ready for vision analysis."""

    __tablename__ = "frames"

    media_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("media.id"), index=True)
    frame_index: Mapped[int] = mapped_column(Integer, default=0)
    timestamp_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    s3_key: Mapped[str] = mapped_column(String(1000))
    annotated_s3_key: Mapped[str] = mapped_column(String(1000), nullable=True)
    heatmap_s3_key: Mapped[str] = mapped_column(String(1000), nullable=True)
    width: Mapped[int] = mapped_column(Integer, nullable=True)
    height: Mapped[int] = mapped_column(Integer, nullable=True)
    gps_lat: Mapped[float] = mapped_column(Float, nullable=True)
    gps_lng: Mapped[float] = mapped_column(Float, nullable=True)

    media: Mapped["Media"] = relationship(back_populates="frames")
    detections: Mapped[list["Detection"]] = relationship(back_populates="frame", cascade="all, delete-orphan")
