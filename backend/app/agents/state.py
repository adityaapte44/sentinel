"""Shared state threaded through the LangGraph inspection-analysis pipeline."""
from typing import TypedDict


class DefectCandidate(TypedDict, total=False):
    tracking_id: str
    damage_type: str
    confidence: float
    measurements: dict
    frame_ids: list[str]
    representative_frame_id: str
    representative_image_url: str
    bboxes: list[dict]
    # Filled in progressively by later agent nodes:
    title: str
    description: str
    severity: str
    risk_score: float
    recommended_action: str
    estimated_repair_cost_usd: float
    priority_rank: int
    compliance_notes: str


class InspectionAnalysisState(TypedDict, total=False):
    inspection_id: str
    asset_id: str
    asset_type: str
    asset_name: str
    org_id: str
    candidates: list[DefectCandidate]
    overall_risk_score: float
    executive_summary: str
    report_sections: dict
    errors: list[str]
