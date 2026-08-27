import uuid

from sqlalchemy import String, Float, ForeignKey, Enum as SAEnum, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import UUIDMixin, TimestampMixin
from app.models.enums import AssetType
from app.db.session import Base


class Asset(Base, UUIDMixin, TimestampMixin):
    """A piece of infrastructure being monitored (bridge, roof, rail segment, etc.)."""

    __tablename__ = "assets"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_type: Mapped[AssetType] = mapped_column(SAEnum(AssetType, name="asset_type"))
    code: Mapped[str] = mapped_column(String(100), nullable=True)  # e.g. internal asset tag
    description: Mapped[str] = mapped_column(String(2000), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=True)
    address: Mapped[str] = mapped_column(String(500), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)

    organization: Mapped["Organization"] = relationship(back_populates="assets")
    inspections: Mapped[list["Inspection"]] = relationship(back_populates="asset")
