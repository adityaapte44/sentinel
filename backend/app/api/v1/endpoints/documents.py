import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from openai import OpenAIError
from sqlalchemy.orm import Session

from app.agents.llm import run_text
from app.agents.prompts import RAG_ANSWER_SYSTEM
from app.agents.rag import retrieve_chunks
from app.core.deps import get_current_user, get_db, require_min_role
from app.models.document import Document
from app.models.enums import DocumentType, UserRole
from app.models.user import User
from app.schemas.document import DocumentOut, RagCitation, RagQueryRequest, RagQueryResponse
from app.services import storage
from app.services.audit import log_action
from app.workers.tasks import ingest_document_task

router = APIRouter(prefix="/documents", tags=["documents", "rag"])

logger = logging.getLogger(__name__)

MAX_DOCUMENT_BYTES = 50 * 1024 * 1024


@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Document).filter(Document.org_id == current_user.org_id).order_by(Document.created_at.desc()).all()


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile,
    doc_type: DocumentType,
    title: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.ENGINEER)),
):
    """Upload an engineering manual, inspection standard, OSHA doc, ASTM standard,
    bridge manual, building code, or maintenance procedure for RAG indexing."""
    content = await file.read(MAX_DOCUMENT_BYTES + 1)
    if len(content) > MAX_DOCUMENT_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Document is larger than 50 MB")
    key = storage.build_key("documents", str(current_user.org_id), f"{uuid.uuid4()}-{file.filename}")
    storage.upload_bytes(key, content, file.content_type or "application/octet-stream")

    document = Document(
        org_id=current_user.org_id,
        title=title or file.filename,
        doc_type=doc_type,
        s3_key=key,
        uploaded_by=current_user.id,
        status="processing",
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    ingest_document_task.delay(str(document.id))
    log_action(db, user=current_user, action="document.upload", resource_type="document", resource_id=str(document.id))
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.ENGINEER)),
):
    document = db.query(Document).filter(Document.id == document_id, Document.org_id == current_user.org_id).first()
    if not document:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    db.delete(document)
    db.commit()
    log_action(db, user=current_user, action="document.delete", resource_type="document", resource_id=str(document_id))


@router.post("/query", response_model=RagQueryResponse)
def query_documents(
    payload: RagQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Answers a question grounded in the org's uploaded standards/manuals via RAG."""
    try:
        return _answer(db, payload, current_user)
    except OpenAIError as exc:
        logger.exception("RAG query failed")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The AI service is unavailable. Check that OPENAI_API_KEY is set and valid."
        ) from exc


def _answer(db: Session, payload: RagQueryRequest, current_user: User) -> RagQueryResponse:
    chunks = retrieve_chunks(
        db, org_id=current_user.org_id, query=payload.question, doc_types=payload.doc_types, top_k=payload.top_k
    )
    if not chunks:
        return RagQueryResponse(answer="No indexed documents match this question yet. Upload relevant standards or manuals first.", citations=[])

    excerpts_text = "\n\n".join(f"[{i + 1}] ({c['document_title']}) {c['excerpt']}" for i, c in enumerate(chunks))
    answer = run_text(system_prompt=RAG_ANSWER_SYSTEM, user_text=f"Question: {payload.question}\n\nExcerpts:\n{excerpts_text}")

    return RagQueryResponse(
        answer=answer,
        citations=[RagCitation(**c) for c in chunks],
    )
