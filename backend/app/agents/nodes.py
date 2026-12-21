"""LangGraph node functions: each takes the shared InspectionAnalysisState and
returns a partial state update. Nodes iterate `state["candidates"]` — the
tracked defect candidates assembled from the CV pipeline before this graph runs.
"""
import json
import logging
import uuid

from sqlalchemy.orm import Session

from app.agents import prompts, schemas
from app.agents.llm import run_structured
from app.agents.rag import retrieve_chunks
from app.agents.state import InspectionAnalysisState

logger = logging.getLogger(__name__)


def vision_agent_node(state: InspectionAnalysisState) -> dict:
    updated = []
    for c in state["candidates"]:
        image_url = c.get("representative_image_url")
        if not image_url:
            updated.append(c)
            continue
        try:
            result = run_structured(
                system_prompt=prompts.VISION_AGENT_SYSTEM,
                user_text=(
                    f"Computer-vision detector guess: damage_type={c.get('damage_type')}, "
                    f"confidence={c.get('confidence'):.2f}. Confirm or correct this classification "
                    f"from the image and describe what you see."
                ),
                schema=schemas.VISION_AGENT_SCHEMA,
                schema_name="vision_agent_result",
                image_urls=[image_url],
            )
            c["description"] = result["description"]
            c["confidence"] = float(result["visual_confidence"])
            if not result["is_genuine_defect"]:
                logger.info("Vision agent rejected candidate %s: %s", c.get("tracking_id"), result["description"])
                continue
            c["damage_type"] = result["confirmed_damage_type"]
        except Exception:
            logger.exception("vision_agent_node failed for candidate %s", c.get("tracking_id"))
        updated.append(c)
    return {"candidates": updated}


def damage_classifier_node(state: InspectionAnalysisState) -> dict:
    updated = []
    for c in state["candidates"]:
        try:
            result = run_structured(
                system_prompt=prompts.DAMAGE_CLASSIFIER_SYSTEM,
                user_text=(
                    f"Asset type: {state.get('asset_type')}. Preliminary damage_type: {c.get('damage_type')}. "
                    f"Vision description: {c.get('description', 'n/a')}. Measurements: {json.dumps(c.get('measurements', {}))}."
                ),
                schema=schemas.DAMAGE_CLASSIFIER_SCHEMA,
                schema_name="damage_classification",
            )
            c["damage_type"] = result["damage_type"]
            c["title"] = result["title"]
        except Exception:
            logger.exception("damage_classifier_node failed for candidate %s", c.get("tracking_id"))
            c.setdefault("title", (c.get("damage_type") or "defect").replace("_", " ").title())
        updated.append(c)
    return {"candidates": updated}


def measurement_agent_node(state: InspectionAnalysisState) -> dict:
    updated = []
    for c in state["candidates"]:
        try:
            result = run_structured(
                system_prompt=prompts.MEASUREMENT_AGENT_SYSTEM,
                user_text=f"Raw measurements: {json.dumps(c.get('measurements', {}))}",
                schema=schemas.MEASUREMENT_AGENT_SCHEMA,
                schema_name="measurement_summary",
            )
            c["measurements"] = {
                **c.get("measurements", {}),
                "summary": result["summary"],
                "calibrated_confidence": result["calibrated_confidence"],
            }
        except Exception:
            logger.exception("measurement_agent_node failed for candidate %s", c.get("tracking_id"))
        updated.append(c)
    return {"candidates": updated}


def risk_assessor_node(state: InspectionAnalysisState) -> dict:
    updated = []
    for c in state["candidates"]:
        try:
            result = run_structured(
                system_prompt=prompts.RISK_ASSESSOR_SYSTEM,
                user_text=(
                    f"Asset type: {state.get('asset_type')}. Damage type: {c.get('damage_type')}. "
                    f"Measurements: {json.dumps(c.get('measurements', {}))}."
                ),
                schema=schemas.RISK_ASSESSOR_SCHEMA,
                schema_name="risk_assessment",
            )
            c["severity"] = result["severity"]
            c["risk_score"] = float(result["risk_score"])
        except Exception:
            logger.exception("risk_assessor_node failed for candidate %s", c.get("tracking_id"))
            c.setdefault("severity", "medium")
            c.setdefault("risk_score", 50.0)
        updated.append(c)

    overall = round(sum(c.get("risk_score", 0) for c in updated) / max(1, len(updated)), 1) if updated else 0.0
    return {"candidates": updated, "overall_risk_score": overall}


def recommendation_agent_node(state: InspectionAnalysisState) -> dict:
    candidates = state["candidates"]
    if not candidates:
        return {"candidates": candidates}
    try:
        payload = [
            {
                "tracking_id": c.get("tracking_id"),
                "damage_type": c.get("damage_type"),
                "severity": c.get("severity"),
                "measurements": c.get("measurements", {}),
            }
            for c in candidates
        ]
        result = run_structured(
            system_prompt=prompts.RECOMMENDATION_AGENT_SYSTEM,
            user_text=f"Defects to prioritize and recommend action for:\n{json.dumps(payload)}",
            schema=schemas.RECOMMENDATION_AGENT_SCHEMA,
            schema_name="recommendations",
        )
        by_id = {r["tracking_id"]: r for r in result["recommendations"]}
        for c in candidates:
            rec = by_id.get(c.get("tracking_id"))
            if rec:
                c["recommended_action"] = rec["recommended_action"]
                c["estimated_repair_cost_usd"] = rec["estimated_repair_cost_usd"]
                c["priority_rank"] = rec["priority_rank"]
    except Exception:
        logger.exception("recommendation_agent_node failed")
    return {"candidates": candidates}


def compliance_agent_node(db: Session):
    def _node(state: InspectionAnalysisState) -> dict:
        updated = []
        for c in state["candidates"]:
            try:
                chunks = retrieve_chunks(
                    db,
                    org_id=uuid.UUID(state["org_id"]),
                    query=f"{state.get('asset_type')} {c.get('damage_type')} inspection standard requirement",
                    top_k=4,
                )
                if not chunks:
                    c["compliance_notes"] = "No applicable uploaded standard found."
                else:
                    excerpts_text = "\n\n".join(
                        f"[{i + 1}] ({ch['document_title']}) {ch['excerpt'][:1200]}" for i, ch in enumerate(chunks)
                    )
                    result = run_structured(
                        system_prompt=prompts.COMPLIANCE_AGENT_SYSTEM,
                        user_text=(
                            f"Defect: {c.get('title', c.get('damage_type'))} — {c.get('description', '')}\n\n"
                            f"Excerpts:\n{excerpts_text}"
                        ),
                        schema=schemas.COMPLIANCE_AGENT_SCHEMA,
                        schema_name="compliance_result",
                    )
                    c["compliance_notes"] = result["compliance_notes"]
            except Exception:
                logger.exception("compliance_agent_node failed for candidate %s", c.get("tracking_id"))
                db.rollback()  # retrieval shares this session; a failed query would poison it
                c.setdefault("compliance_notes", "Compliance check unavailable.")
            updated.append(c)
        return {"candidates": updated}

    return _node


def report_writer_node(state: InspectionAnalysisState) -> dict:
    try:
        payload = [
            {
                "title": c.get("title"),
                "damage_type": c.get("damage_type"),
                "severity": c.get("severity"),
                "risk_score": c.get("risk_score"),
                "recommended_action": c.get("recommended_action"),
                "estimated_repair_cost_usd": c.get("estimated_repair_cost_usd"),
            }
            for c in state["candidates"]
        ]
        result = run_structured(
            system_prompt=prompts.REPORT_WRITER_SYSTEM,
            user_text=(
                f"Asset: {state.get('asset_name')} ({state.get('asset_type')}). "
                f"Overall risk score: {state.get('overall_risk_score')}.\n"
                f"Defects:\n{json.dumps(payload)}"
            ),
            schema=schemas.REPORT_WRITER_SCHEMA,
            schema_name="inspection_report",
        )
        return {
            "executive_summary": result["executive_summary"],
            "report_sections": {
                "key_findings": result["key_findings"],
                "maintenance_schedule": result["maintenance_schedule"],
            },
        }
    except Exception:
        logger.exception("report_writer_node failed")
        return {
            "executive_summary": "Report generation encountered an error; findings below are still valid.",
            "report_sections": {},
        }
