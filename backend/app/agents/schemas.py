"""JSON schemas for each agent's structured output (OpenAI Structured Outputs)."""

VISION_AGENT_SCHEMA = {
    "type": "object",
    "properties": {
        "is_genuine_defect": {"type": "boolean"},
        "confirmed_damage_type": {"type": "string"},
        "description": {"type": "string"},
        "visual_confidence": {"type": "number"},
    },
    "required": ["is_genuine_defect", "confirmed_damage_type", "description", "visual_confidence"],
    "additionalProperties": False,
}

DAMAGE_CLASSIFIER_SCHEMA = {
    "type": "object",
    "properties": {
        "damage_type": {
            "type": "string",
            "enum": [
                "concrete_crack", "corrosion", "rust", "leak", "broken_weld", "loose_bolt",
                "surface_defect", "water_intrusion", "electrical_hotspot", "solar_panel_defect",
                "roof_damage", "bridge_damage", "road_deterioration", "rail_defect",
                "missing_material", "other",
            ],
        },
        "title": {"type": "string"},
    },
    "required": ["damage_type", "title"],
    "additionalProperties": False,
}

MEASUREMENT_AGENT_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "calibrated_confidence": {"type": "number"},
    },
    "required": ["summary", "calibrated_confidence"],
    "additionalProperties": False,
}

RISK_ASSESSOR_SCHEMA = {
    "type": "object",
    "properties": {
        "severity": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
        "risk_score": {"type": "number"},
        "rationale": {"type": "string"},
    },
    "required": ["severity", "risk_score", "rationale"],
    "additionalProperties": False,
}

RECOMMENDATION_ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "tracking_id": {"type": "string"},
        "recommended_action": {"type": "string"},
        "estimated_repair_cost_usd": {"type": "number"},
        "priority_rank": {"type": "integer"},
    },
    "required": ["tracking_id", "recommended_action", "estimated_repair_cost_usd", "priority_rank"],
    "additionalProperties": False,
}

RECOMMENDATION_AGENT_SCHEMA = {
    "type": "object",
    "properties": {
        "recommendations": {"type": "array", "items": RECOMMENDATION_ITEM_SCHEMA},
    },
    "required": ["recommendations"],
    "additionalProperties": False,
}

COMPLIANCE_AGENT_SCHEMA = {
    "type": "object",
    "properties": {
        "compliance_notes": {"type": "string"},
        "citations_used": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["compliance_notes", "citations_used"],
    "additionalProperties": False,
}

REPORT_WRITER_SCHEMA = {
    "type": "object",
    "properties": {
        "executive_summary": {"type": "string"},
        "key_findings": {"type": "array", "items": {"type": "string"}},
        "maintenance_schedule": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "timeframe": {"type": "string"},
                    "action": {"type": "string"},
                },
                "required": ["timeframe", "action"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["executive_summary", "key_findings", "maintenance_schedule"],
    "additionalProperties": False,
}
