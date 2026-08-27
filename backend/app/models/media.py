import uuid
from datetime import datetime

from sqlalchemy import String, ForeignKey, Enum as SAEnum, Float, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import UUIDMixin, TimestampMixin
from app.models.enums import MediaType, MediaStatus
from app.db.session import Base


class Media(Base, UUIDMixin, TimestampMixin):
    """A raw uploaded file: drone/phone/robot video, photo, 360 image, or report doc."""

    __tablename__ = "media"

    inspection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("inspections.id"), index=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    media_type: Mapped[MediaType] = mapped_column(SAEnum(MediaType, name="media_type"))
    status: Mapped[MediaStatus] = mapped_column(SAEnum(MediaStatus, name="media_status"), default=MediaStatus.UPLOADED)
    original_filename: Mapped[str] = mapped_column(String(500))
    s3_key: Mapped[str] = mapped_column(String(1000))
    content_type: Mapped[str] = mapped_column(String(100), nullable=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    gps_lat: Mapped[float] = mapped_column(Float, nullable=True)
    gps_lng: Mapped[float] = mapped_column(Float, nullable=True)
    source_device: Mapped[str] = mapped_column(String(100), nullable=True)  # drone / phone / robot / fixed_cam
    error_message: Mapped[str] = mapped_column(String(2000), nullable=True)

    inspection: Mapped["Inspection"] = relationship(back_populates="media_items")
    frames: Mapped[list["Frame"]] = relationship(back_populates="media", cascade="all, delete-orphan")
