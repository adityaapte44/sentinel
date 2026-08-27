import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import NotificationType


class AuditLogOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID | None
    action: str
    resource_type: str
    resource_id: str | None
    details: dict
    ip_address: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationOut(BaseModel):
    id: uuid.UUID
    type: NotificationType
    title: str
    body: str | None
    link: str | None
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScheduledInspectionCreate(BaseModel):
    asset_id: uuid.UUID
    cron_expression: str
    assigned_to: uuid.UUID | None = None
    notes: str | None = None


class ScheduledInspectionOut(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    assigned_to: uuid.UUID | None
    cron_expression: str
    next_run_at: datetime | None
    is_active: bool
    notes: str | None

    model_config = ConfigDict(from_attributes=True)


class ApiKeyCreate(BaseModel):
    name: str


class ApiKeyCreated(BaseModel):
    id: uuid.UUID
    name: str
    prefix: str
    plaintext_key: str  # only ever returned once, at creation time


class ApiKeyOut(BaseModel):
    id: uuid.UUID
    name: str
    prefix: str
    last_used_at: datetime | None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WebhookCreate(BaseModel):
    url: str
    event_types: list[str]


class WebhookOut(BaseModel):
    id: uuid.UUID
    url: str
    event_types: list
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
