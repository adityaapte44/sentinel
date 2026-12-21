from app.services.pdf import render_report_pdf


def test_render_report_pdf_produces_valid_pdf_bytes():
    pdf_bytes = render_report_pdf(
        asset_name="Test Bridge",
        inspection_title="Q3 Drone Survey",
        inspected_at="2026-08-26",
        executive_summary="Overall condition is fair with one high-severity finding requiring attention.",
        risk_score=42.5,
        defects=[
            {
                "damage_type": "concrete_crack",
                "severity": "high",
                "confidence": 0.87,
                "estimated_repair_cost_usd": 12000,
                "recommended_action": "Seal crack and monitor monthly.",
                "title": "Deck crack near pier 3",
                "description": "A 1.2m longitudinal crack was observed near pier 3.",
                "measurements": {"length_mm": 1200, "width_mm": 3.2},
                "compliance_notes": "Per ACI 318, cracks exceeding 0.3mm width require monitoring.",
            }
        ],
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 500


def test_render_report_pdf_handles_no_defects():
    pdf_bytes = render_report_pdf(
        asset_name="Test Warehouse",
        inspection_title="Routine Check",
        inspected_at="2026-08-26",
        executive_summary="No defects found.",
        risk_score=0,
        defects=[],
    )
    assert pdf_bytes.startswith(b"%PDF")


def test_render_report_pdf_treats_user_text_as_text_not_markup():
    """Markup in user/LLM text must not be parsed: <img src> would make the worker fetch URLs."""
    hostile = '<img src="http://127.0.0.1:1/x.png"/> <b>unclosed & R&D'
    pdf_bytes = render_report_pdf(
        asset_name=hostile,
        inspection_title=hostile,
        inspected_at="2026-08-26",
        executive_summary=hostile,
        risk_score=1,
        defects=[{
            "damage_type": "rust", "severity": "low", "title": hostile, "description": hostile,
            "measurements": {hostile: hostile}, "compliance_notes": hostile,
        }],
    )
    assert pdf_bytes.startswith(b"%PDF")
