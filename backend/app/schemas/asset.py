import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from app.models.enums import AssetType


class AssetCreate(BaseModel):
    name: str
    asset_type: AssetType
    code: str | None = None
    description: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    address: str | None = None
    metadata_json: dict = {}


class AssetUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    address: str | None = None
    metadata_json: dict | None = None

    @field_validator("name", "metadata_json")
    @classmethod
    def _not_null(cls, value):
        if value is None:
            raise ValueError("must not be null")
        return value


class AssetOut(BaseModel):
    id: uuid.UUID
    org_id: uuid.UUID
    name: str
    asset_type: AssetType
    code: str | None
    description: str | None
    latitude: float | None
    longitude: float | None
    address: str | None
    metadata_json: dict
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AssetSummary(AssetOut):
    open_defect_count: int = 0
    critical_defect_count: int = 0
    last_inspection_at: datetime | None = None
    risk_score: float | None = None
