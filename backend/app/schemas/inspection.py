import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import InspectionStatus, MediaType, MediaStatus


class InspectionCreate(BaseModel):
    asset_id: uuid.UUID
    title: str
    scheduled_for: datetime | None = None


class InspectionOut(BaseModel):
    id: uuid.UUID
    asset_id: uuid.UUID
    inspector_id: uuid.UUID | None
    title: str
    status: InspectionStatus
    scheduled_for: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    overall_risk_score: float | None
    summary: dict
    error_message: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MediaOut(BaseModel):
    id: uuid.UUID
    inspection_id: uuid.UUID
    media_type: MediaType
    status: MediaStatus
    original_filename: str
    duration_seconds: float | None
    gps_lat: float | None
    gps_lng: float | None
    source_device: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PresignedUploadRequest(BaseModel):
    filename: str
    content_type: str
    media_type: MediaType
    source_device: str | None = None


class PresignedUploadResponse(BaseModel):
    media_id: uuid.UUID
    upload_url: str
    s3_key: str
    fields: dict = {}
