import uuid

from sqlalchemy import ForeignKey, String, Float, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import UUIDMixin, TimestampMixin
from app.db.session import Base


class Report(Base, UUIDMixin, TimestampMixin):
    """A generated inspection report (executive summary + full findings + PDF export)."""

    __tablename__ = "reports"

    inspection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("inspections.id"), index=True)

    executive_summary: Mapped[str] = mapped_column(String(8000), nullable=True)
    risk_score: Mapped[float] = mapped_column(Float, nullable=True)
    sections: Mapped[dict] = mapped_column(JSON, default=dict)  # structured report body
    pdf_s3_key: Mapped[str] = mapped_column(String(1000), nullable=True)
    generated_by: Mapped[str] = mapped_column(String(100), default="report_writer_agent")

    inspection: Mapped["Inspection"] = relationship(back_populates="reports")
