import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.models.inspection import Inspection
from app.models.report import Report
from app.models.user import User
from app.schemas.report import ReportOut
from app.services import storage

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/inspection/{inspection_id}", response_model=ReportOut)
def get_report_for_inspection(inspection_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = (
        db.query(Report)
        .join(Inspection, Inspection.id == Report.inspection_id)
        .filter(Report.inspection_id == inspection_id, Inspection.org_id == current_user.org_id)
        .order_by(Report.created_at.desc())
        .first()
    )
    if not report:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    return report


@router.get("/{report_id}/download-url")
def get_download_url(report_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = (
        db.query(Report)
        .join(Inspection, Inspection.id == Report.inspection_id)
        .filter(Report.id == report_id, Inspection.org_id == current_user.org_id)
        .first()
    )
    if not report or not report.pdf_s3_key:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report PDF not found")
    return {"url": storage.presigned_get_url(report.pdf_s3_key)}
