import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import DamageType, Severity, DefectStatus


class DefectOut(BaseModel):
    id: uuid.UUID
    inspection_id: uuid.UUID
    asset_id: uuid.UUID
    damage_type: DamageType
    severity: Severity
    status: DefectStatus
    title: str
    description: str | None
    recommended_action: str | None
    compliance_notes: str | None
    estimated_repair_cost_usd: float | None
    priority_rank: int | None
    confidence: float | None
    measurements: dict
    location: dict
    progression: list
    representative_frame_id: uuid.UUID | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DefectUpdate(BaseModel):
    status: DefectStatus | None = None
    severity: Severity | None = None
    recommended_action: str | None = Field(None, max_length=2000)

    @field_validator("status", "severity")
    @classmethod
    def _not_null(cls, value):
        if value is None:
            raise ValueError("must not be null")
        return value


class DetectionOut(BaseModel):
    id: uuid.UUID
    frame_id: uuid.UUID
    damage_type: DamageType
    confidence: float
    bbox: dict
    mask_s3_key: str | None
    tracking_id: str | None
    measurements: dict
    model_source: str | None

    model_config = ConfigDict(from_attributes=True)


class FrameOut(BaseModel):
    id: uuid.UUID
    media_id: uuid.UUID
    frame_index: int
    timestamp_seconds: float
    s3_key: str
    annotated_s3_key: str | None
    heatmap_s3_key: str | None
    width: int | None
    height: int | None
    gps_lat: float | None
    gps_lng: float | None
    detections: list[DetectionOut] = []

    model_config = ConfigDict(from_attributes=True)
