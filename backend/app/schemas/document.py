import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import DocumentType


class DocumentOut(BaseModel):
    id: uuid.UUID
    title: str
    doc_type: DocumentType
    page_count: int | None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RagQueryRequest(BaseModel):
    question: str
    doc_types: list[DocumentType] | None = None
    top_k: int = Field(6, ge=1, le=50)


class RagCitation(BaseModel):
    document_id: uuid.UUID
    document_title: str
    chunk_index: int
    page_number: int | None
    excerpt: str
    similarity: float


class RagQueryResponse(BaseModel):
    answer: str
    citations: list[RagCitation]
