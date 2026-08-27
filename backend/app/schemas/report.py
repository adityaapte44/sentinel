import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReportOut(BaseModel):
    id: uuid.UUID
    inspection_id: uuid.UUID
    executive_summary: str | None
    risk_score: float | None
    sections: dict
    pdf_s3_key: str | None
    generated_by: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
