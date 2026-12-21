from datetime import datetime
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.models.asset import Asset
from app.models.defect import Defect
from app.models.enums import DamageType, Severity
from app.models.inspection import Inspection
from app.models.user import User
from app.schemas.defect import DefectOut
from app.schemas.inspection import InspectionOut

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/inspections", response_model=list[InspectionOut])
def search_inspections(
    asset_id: uuid.UUID | None = None,
    inspector_id: uuid.UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Inspection).filter(Inspection.org_id == current_user.org_id)
    if asset_id:
        query = query.filter(Inspection.asset_id == asset_id)
    if inspector_id:
        query = query.filter(Inspection.inspector_id == inspector_id)
    if date_from:
        query = query.filter(Inspection.created_at >= date_from)
    if date_to:
        query = query.filter(Inspection.created_at <= date_to)
    return query.order_by(Inspection.created_at.desc()).limit(200).all()


@router.get("/defects", response_model=list[DefectOut])
def search_defects(
    damage_type: DamageType | None = None,
    severity: Severity | None = None,
    asset_id: uuid.UUID | None = None,
    near_lat: float | None = None,
    near_lng: float | None = None,
    radius_km: float = 5.0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Defect).join(Inspection, Inspection.id == Defect.inspection_id).filter(
        Inspection.org_id == current_user.org_id
    )
    if damage_type:
        query = query.filter(Defect.damage_type == damage_type)
    if severity:
        query = query.filter(Defect.severity == severity)
    if asset_id:
        query = query.filter(Defect.asset_id == asset_id)

    results = query.order_by(Defect.created_at.desc()).limit(500).all()

    if near_lat is not None and near_lng is not None:
        assets_by_id = {a.id: a for a in db.query(Asset).filter(Asset.org_id == current_user.org_id).all()}
        results = [
            d for d in results
            if (a := assets_by_id.get(d.asset_id)) and a.latitude is not None and a.longitude is not None
            and _haversine_km(near_lat, near_lng, a.latitude, a.longitude) <= radius_km
        ]
    return results


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    from math import radians, sin, cos, sqrt, atan2

    r = 6371.0
    dlat, dlng = radians(lat2 - lat1), radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    return r * 2 * atan2(sqrt(a), sqrt(1 - a))
