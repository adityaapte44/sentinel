import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String, Integer, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import settings
from app.models.base import UUIDMixin, TimestampMixin
from app.models.enums import DocumentType
from app.db.session import Base


class Document(Base, UUIDMixin, TimestampMixin):
    """A reference document uploaded for RAG (standards, manuals, codes)."""

    __tablename__ = "documents"

    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id"), index=True)
    title: Mapped[str] = mapped_column(String(500))
    doc_type: Mapped[DocumentType] = mapped_column(SAEnum(DocumentType, name="document_type"))
    s3_key: Mapped[str] = mapped_column(String(1000))
    uploaded_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    page_count: Mapped[int] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="processing")  # processing/indexed/failed

    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base, UUIDMixin, TimestampMixin):
    """A chunk of a reference document with its embedding, for pgvector similarity search."""

    __tablename__ = "document_chunks"

    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("documents.id"), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    page_number: Mapped[int] = mapped_column(Integer, nullable=True)
    content: Mapped[str] = mapped_column(String(8000))
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.EMBEDDING_DIM), nullable=True)

    document: Mapped["Document"] = relationship(back_populates="chunks")
