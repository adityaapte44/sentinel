import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_min_role
from app.models.asset import Asset
from app.models.defect import Defect
from app.models.enterprise import ScheduledInspection
from app.models.enums import AssetType, CLOSED_DEFECT_STATUSES, Severity, UserRole
from app.models.inspection import Inspection
from app.models.user import User
from app.schemas.asset import AssetCreate, AssetOut, AssetSummary, AssetUpdate
from app.services.audit import log_action

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=list[AssetSummary])
def list_assets(
    asset_type: AssetType | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Asset).filter(Asset.org_id == current_user.org_id)
    if asset_type:
        query = query.filter(Asset.asset_type == asset_type)
    if q:
        query = query.filter(Asset.name.ilike(f"%{q}%"))
    assets = query.order_by(Asset.name).all()

    summaries = []
    for asset in assets:
        open_count = db.query(func.count(Defect.id)).filter(
            Defect.asset_id == asset.id, Defect.status.not_in(CLOSED_DEFECT_STATUSES)
        ).scalar()
        critical_count = db.query(func.count(Defect.id)).filter(
            Defect.asset_id == asset.id, Defect.severity == Severity.CRITICAL, Defect.status.not_in(CLOSED_DEFECT_STATUSES)
        ).scalar()
        last_inspection = db.query(func.max(Inspection.completed_at)).filter(Inspection.asset_id == asset.id).scalar()
        risk_score = db.query(func.max(Inspection.overall_risk_score)).filter(Inspection.asset_id == asset.id).scalar()
        summaries.append(
            AssetSummary(
                **AssetOut.model_validate(asset).model_dump(),
                open_defect_count=open_count or 0,
                critical_defect_count=critical_count or 0,
                last_inspection_at=last_inspection,
                risk_score=risk_score,
            )
        )
    return summaries


@router.post("", response_model=AssetOut, status_code=status.HTTP_201_CREATED)
def create_asset(
    payload: AssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.ENGINEER)),
):
    asset = Asset(org_id=current_user.org_id, **payload.model_dump())
    db.add(asset)
    db.commit()
    db.refresh(asset)
    log_action(db, user=current_user, action="asset.create", resource_type="asset", resource_id=str(asset.id))
    return asset


@router.get("/{asset_id}", response_model=AssetOut)
def get_asset(asset_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.org_id == current_user.org_id).first()
    if not asset:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Asset not found")
    return asset


@router.patch("/{asset_id}", response_model=AssetOut)
def update_asset(
    asset_id: uuid.UUID,
    payload: AssetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.ENGINEER)),
):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.org_id == current_user.org_id).first()
    if not asset:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Asset not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(asset, k, v)
    db.commit()
    db.refresh(asset)
    log_action(db, user=current_user, action="asset.update", resource_type="asset", resource_id=str(asset.id))
    return asset


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(
    asset_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.MANAGER)),
):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.org_id == current_user.org_id).first()
    if not asset:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Asset not found")
    for model in (Inspection, ScheduledInspection):
        if db.query(model.id).filter(model.asset_id == asset.id).first():
            raise HTTPException(status.HTTP_409_CONFLICT, "Asset has inspections or schedules and cannot be deleted")
    db.delete(asset)
    db.commit()
    log_action(db, user=current_user, action="asset.delete", resource_type="asset", resource_id=str(asset_id))
