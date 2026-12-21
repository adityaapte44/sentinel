import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_min_role
from app.core.security import hash_password
from app.models.asset import Asset
from app.models.enterprise import ApiKey, AuditLog, Notification, ScheduledInspection, Webhook
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.enterprise import (
    ApiKeyCreate, ApiKeyCreated, ApiKeyOut, AuditLogOut, NotificationOut,
    ScheduledInspectionCreate, ScheduledInspectionOut, WebhookCreate, WebhookOut,
)

router = APIRouter(tags=["enterprise"])


# ---- Audit log ----
@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.MANAGER)),
):
    return (
        db.query(AuditLog)
        .filter(AuditLog.org_id == current_user.org_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )


# ---- Notifications ----
@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(unread_only: bool = False, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    return query.order_by(Notification.created_at.desc()).limit(100).all()


@router.patch("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(notification_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    notif = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not notif:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


# ---- Scheduled inspections ----
@router.get("/scheduled-inspections", response_model=list[ScheduledInspectionOut])
def list_scheduled(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(ScheduledInspection).filter(ScheduledInspection.org_id == current_user.org_id).all()


@router.post("/scheduled-inspections", response_model=ScheduledInspectionOut, status_code=status.HTTP_201_CREATED)
def create_scheduled(
    payload: ScheduledInspectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role(UserRole.MANAGER)),
):
    if not db.query(Asset.id).filter(Asset.id == payload.asset_id, Asset.org_id == current_user.org_id).first():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Asset not found")
    if payload.assigned_to and not db.query(User.id).filter(
        User.id == payload.assigned_to, User.org_id == current_user.org_id
    ).first():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Assignee not found")

    scheduled = ScheduledInspection(org_id=current_user.org_id, created_by=current_user.id, **payload.model_dump())
    db.add(scheduled)
    db.commit()
    db.refresh(scheduled)
    return scheduled


@router.delete("/scheduled-inspections/{scheduled_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scheduled(scheduled_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(require_min_role(UserRole.MANAGER))):
    scheduled = db.query(ScheduledInspection).filter(ScheduledInspection.id == scheduled_id, ScheduledInspection.org_id == current_user.org_id).first()
    if not scheduled:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    db.delete(scheduled)
    db.commit()


# ---- API keys ----
@router.get("/api-keys", response_model=list[ApiKeyOut])
def list_api_keys(db: Session = Depends(get_db), current_user: User = Depends(require_min_role(UserRole.ADMINISTRATOR))):
    return db.query(ApiKey).filter(ApiKey.org_id == current_user.org_id).all()


@router.post("/api-keys", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
def create_api_key(payload: ApiKeyCreate, db: Session = Depends(get_db), current_user: User = Depends(require_min_role(UserRole.ADMINISTRATOR))):
    raw_key = "sk_live_" + secrets.token_urlsafe(32)
    key = ApiKey(
        org_id=current_user.org_id,
        created_by=current_user.id,
        name=payload.name,
        prefix=raw_key[:12],
        key_hash=hash_password(raw_key),
    )
    db.add(key)
    db.commit()
    db.refresh(key)
    return ApiKeyCreated(id=key.id, name=key.name, prefix=key.prefix, plaintext_key=raw_key)


@router.delete("/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_api_key(key_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(require_min_role(UserRole.ADMINISTRATOR))):
    key = db.query(ApiKey).filter(ApiKey.id == key_id, ApiKey.org_id == current_user.org_id).first()
    if not key:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    key.is_active = False
    db.commit()


# ---- Webhooks ----
@router.get("/webhooks", response_model=list[WebhookOut])
def list_webhooks(db: Session = Depends(get_db), current_user: User = Depends(require_min_role(UserRole.ADMINISTRATOR))):
    return db.query(Webhook).filter(Webhook.org_id == current_user.org_id).all()


@router.post("/webhooks", response_model=WebhookOut, status_code=status.HTTP_201_CREATED)
def create_webhook(payload: WebhookCreate, db: Session = Depends(get_db), current_user: User = Depends(require_min_role(UserRole.ADMINISTRATOR))):
    webhook = Webhook(org_id=current_user.org_id, url=payload.url, event_types=payload.event_types, secret=secrets.token_hex(24))
    db.add(webhook)
    db.commit()
    db.refresh(webhook)
    return webhook


@router.delete("/webhooks/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_webhook(webhook_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(require_min_role(UserRole.ADMINISTRATOR))):
    webhook = db.query(Webhook).filter(Webhook.id == webhook_id, Webhook.org_id == current_user.org_id).first()
    if not webhook:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    db.delete(webhook)
    db.commit()
