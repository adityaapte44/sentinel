"""Retrieval helper over pgvector-embedded reference documents, shared by the
Compliance Agent and the standalone RAG chat endpoint.
"""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.models.enums import DocumentType
from app.services.embeddings import embed_text


def retrieve_chunks(
    db: Session,
    *,
    org_id: uuid.UUID,
    query: str,
    doc_types: list[DocumentType] | None = None,
    top_k: int = 6,
) -> list[dict]:
    query_embedding = embed_text(query)
    distance_expr = DocumentChunk.embedding.cosine_distance(query_embedding)

    stmt = (
        select(DocumentChunk, Document, distance_expr.label("distance"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(Document.org_id == org_id, Document.status == "indexed")
    )
    if doc_types:
        stmt = stmt.where(Document.doc_type.in_(doc_types))
    stmt = stmt.order_by(distance_expr).limit(top_k)

    rows = db.execute(stmt).all()
    results = []
    for chunk, document, distance in rows:
        results.append(
            {
                "document_id": document.id,
                "document_title": document.title,
                "chunk_index": chunk.chunk_index,
                "page_number": chunk.page_number,
                "excerpt": chunk.content,
                "similarity": round(1 - float(distance), 4) if distance is not None else None,
            }
        )
    return results
