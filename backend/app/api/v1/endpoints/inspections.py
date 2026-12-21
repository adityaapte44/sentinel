import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_min_role
from app.models.asset import Asset
from app.models.enums import InspectionStatus, MediaStatus, UserRole
from app.models.frame import Frame
from app.models.inspection import Inspection
from app.models.media import Media
from app.models.user import User
from app.schemas.defect import FrameOut
from app.schemas.inspection import (
    InspectionCreate, InspectionOut, MediaOut, PresignedUploadRequest, PresignedUploadResponse,
)
from app.services import storage
from app.services.audit import log_action
from app.workers.tasks import extract_frames_task

router = APIRouter(prefix="/inspections", tags=["inspections"])


def _get_org_inspection(db: Session, inspection_id: uuid.UUID, user: User) -> Inspection:
    inspection = db.query(Inspection).filter(
        Inspection.id == inspection_id, Inspection.org_id == user.org_id
    ).first()
    if not inspection:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Inspection not found")
    return inspection


@router.get("", response_model=list[InspectionOut])
def list_inspections(
    asset_id: uuid.UUID | None = None,
    status_filter: InspectionStatus | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Inspection).filter(Inspection.org_id == current_user.org_id)
    if asset_id:
        query = query.filter(Inspection.asset_id == asset_id)
    if status_filter:
        query = query.filter(Inspection.status == status_filter)
    return query.order_by(Inspection.created_at.desc()).all()


@router.post("", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
def create_inspection(
    payload: InspectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.INSPECTOR)),
):
    if not db.query(Asset.id).filter(Asset.id == payload.asset_id, Asset.org_id == current_user.org_id).first():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Asset not found")

    inspection = Inspection(
        org_id=current_user.org_id,
        asset_id=payload.asset_id,
        inspector_id=current_user.id,
        title=payload.title,
        scheduled_for=payload.scheduled_for,
        status=InspectionStatus.PENDING,
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)
    log_action(db, user=current_user, action="inspection.create", resource_type="inspection", resource_id=str(inspection.id))
    return inspection


@router.get("/{inspection_id}", response_model=InspectionOut)
def get_inspection(inspection_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inspection = _get_org_inspection(db, inspection_id, current_user)
    return inspection


@router.post("/{inspection_id}/uploads", response_model=PresignedUploadResponse)
def request_upload(
    inspection_id: uuid.UUID,
    payload: PresignedUploadRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.INSPECTOR)),
):
    inspection = _get_org_inspection(db, inspection_id, current_user)

    key = storage.new_media_key(current_user.org_id, inspection.id, payload.filename)
    media = Media(
        inspection_id=inspection.id,
        uploaded_by=current_user.id,
        media_type=payload.media_type,
        original_filename=payload.filename,
        s3_key=key,
        content_type=payload.content_type,
        source_device=payload.source_device,
        status=MediaStatus.UPLOADED,
    )
    db.add(media)
    db.commit()
    db.refresh(media)

    url = storage.presigned_put_url(key, payload.content_type)
    return PresignedUploadResponse(media_id=media.id, upload_url=url, s3_key=key)


@router.post("/{inspection_id}/uploads/{media_id}/complete", response_model=MediaOut)
def complete_upload(
    inspection_id: uuid.UUID,
    media_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.INSPECTOR)),
):
    """Called by the client once the presigned PUT finishes; kicks off frame extraction."""
    inspection = _get_org_inspection(db, inspection_id, current_user)
    media = db.query(Media).filter(Media.id == media_id, Media.inspection_id == inspection_id).first()
    if not media:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Media not found")

    if media.status != MediaStatus.UPLOADED:
        return media  # already being processed; extracting twice would duplicate its frames

    media.status = MediaStatus.PROCESSING
    if inspection.status != InspectionStatus.ANALYZING:
        inspection.status = InspectionStatus.PROCESSING
        inspection.error_message = None
    db.commit()

    extract_frames_task.delay(str(media.id))
    log_action(db, user=current_user, action="media.upload_complete", resource_type="media", resource_id=str(media.id))
    return media


@router.get("/{inspection_id}/media", response_model=list[MediaOut])
def list_media(inspection_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _get_org_inspection(db, inspection_id, current_user)
    return db.query(Media).filter(Media.inspection_id == inspection_id).all()


@router.get("/{inspection_id}/frames", response_model=list[FrameOut])
def list_frames(inspection_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _get_org_inspection(db, inspection_id, current_user)
    media_ids = [m.id for m in db.query(Media.id).filter(Media.inspection_id == inspection_id).all()]
    frames = db.query(Frame).filter(Frame.media_id.in_(media_ids)).order_by(Frame.timestamp_seconds).all()
    results = []
    for f in frames:
        out = FrameOut.model_validate(f)
        out.s3_key = storage.presigned_get_url(f.s3_key)
        out.annotated_s3_key = storage.presigned_get_url(f.annotated_s3_key) if f.annotated_s3_key else None
        out.heatmap_s3_key = storage.presigned_get_url(f.heatmap_s3_key) if f.heatmap_s3_key else None
        results.append(out)
    return results
