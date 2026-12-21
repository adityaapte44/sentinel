import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.models.asset import Asset
from app.models.defect import Defect
from app.models.enums import CLOSED_DEFECT_STATUSES, Severity
from app.models.inspection import Inspection
from app.models.user import User

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = current_user.org_id
    total_assets = db.query(func.count(Asset.id)).filter(Asset.org_id == org_id).scalar()
    total_inspections = db.query(func.count(Inspection.id)).filter(Inspection.org_id == org_id).scalar()
    open_defects = db.query(func.count(Defect.id)).join(Inspection, Inspection.id == Defect.inspection_id).filter(
        Inspection.org_id == org_id, Defect.status.not_in(CLOSED_DEFECT_STATUSES)
    ).scalar()
    critical_defects = db.query(func.count(Defect.id)).join(Inspection, Inspection.id == Defect.inspection_id).filter(
        Inspection.org_id == org_id, Defect.severity == Severity.CRITICAL, Defect.status.not_in(CLOSED_DEFECT_STATUSES)
    ).scalar()
    avg_risk = db.query(func.avg(Inspection.overall_risk_score)).filter(Inspection.org_id == org_id).scalar()

    by_type = dict(
        db.query(Defect.damage_type, func.count(Defect.id))
        .join(Inspection, Inspection.id == Defect.inspection_id)
        .filter(Inspection.org_id == org_id)
        .group_by(Defect.damage_type)
        .all()
    )
    by_severity = dict(
        db.query(Defect.severity, func.count(Defect.id))
        .join(Inspection, Inspection.id == Defect.inspection_id)
        .filter(Inspection.org_id == org_id)
        .group_by(Defect.severity)
        .all()
    )

    return {
        "total_assets": total_assets or 0,
        "total_inspections": total_inspections or 0,
        "open_defects": open_defects or 0,
        "critical_defects": critical_defects or 0,
        "avg_risk_score": round(avg_risk, 1) if avg_risk else None,
        "defects_by_type": {k.value: v for k, v in by_type.items()},
        "defects_by_severity": {k.value: v for k, v in by_severity.items()},
    }


@router.get("/exports/defects.csv")
def export_defects_csv(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    defects = (
        db.query(Defect)
        .join(Inspection, Inspection.id == Defect.inspection_id)
        .filter(Inspection.org_id == current_user.org_id)
        .order_by(Defect.created_at.desc())
        .all()
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "id", "asset_id", "inspection_id", "damage_type", "severity", "status",
        "title", "confidence", "estimated_repair_cost_usd", "priority_rank", "created_at",
    ])
    for d in defects:
        writer.writerow([
            d.id, d.asset_id, d.inspection_id, d.damage_type.value, d.severity.value, d.status.value,
            d.title, d.confidence, d.estimated_repair_cost_usd, d.priority_rank, d.created_at,
        ])
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sentinel_defects.csv"},
    )
