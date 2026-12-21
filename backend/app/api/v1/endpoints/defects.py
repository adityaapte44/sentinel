import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_min_role
from app.models.defect import Defect
from app.models.enums import UserRole, Severity, DamageType
from app.models.inspection import Inspection
from app.models.user import User
from app.schemas.defect import DefectOut, DefectUpdate
from app.services.audit import log_action

router = APIRouter(prefix="/defects", tags=["defects"])


def _get_org_defect(db: Session, defect_id: uuid.UUID, user: User) -> Defect:
    defect = (
        db.query(Defect)
        .join(Inspection, Inspection.id == Defect.inspection_id)
        .filter(Defect.id == defect_id, Inspection.org_id == user.org_id)
        .first()
    )
    if not defect:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Defect not found")
    return defect


@router.get("", response_model=list[DefectOut])
def list_defects(
    asset_id: uuid.UUID | None = None,
    inspection_id: uuid.UUID | None = None,
    severity: Severity | None = None,
    damage_type: DamageType | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Defect).join(Inspection, Inspection.id == Defect.inspection_id).filter(
        Inspection.org_id == current_user.org_id
    )
    if asset_id:
        query = query.filter(Defect.asset_id == asset_id)
    if inspection_id:
        query = query.filter(Defect.inspection_id == inspection_id)
    if severity:
        query = query.filter(Defect.severity == severity)
    if damage_type:
        query = query.filter(Defect.damage_type == damage_type)
    return query.order_by(Defect.priority_rank.asc().nulls_last(), Defect.created_at.desc()).all()


@router.get("/{defect_id}", response_model=DefectOut)
def get_defect(defect_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    defect = _get_org_defect(db, defect_id, current_user)
    return defect


@router.patch("/{defect_id}", response_model=DefectOut)
def update_defect(
    defect_id: uuid.UUID,
    payload: DefectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.ENGINEER)),
):
    defect = _get_org_defect(db, defect_id, current_user)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(defect, k, v)
    db.commit()
    db.refresh(defect)
    log_action(db, user=current_user, action="defect.update", resource_type="defect", resource_id=str(defect.id), details=payload.model_dump(exclude_unset=True))
    return defect
