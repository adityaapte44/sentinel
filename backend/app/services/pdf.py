"""Renders a Report into a branded PDF using ReportLab."""
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

INK = colors.HexColor("#0B0F14")
ACCENT = colors.HexColor("#3B82F6")
MUTED = colors.HexColor("#64748B")

SEVERITY_COLORS = {
    "critical": colors.HexColor("#DC2626"),
    "high": colors.HexColor("#EA580C"),
    "medium": colors.HexColor("#D97706"),
    "low": colors.HexColor("#16A34A"),
}


# Paragraph() parses its text as markup, and <img src> there makes the server
# fetch the URL, so every user- or LLM-supplied value must go through escape().
def render_report_pdf(
    *,
    asset_name: str,
    inspection_title: str,
    inspected_at: str,
    executive_summary: str,
    risk_score: float | None,
    defects: list[dict],
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        title=f"Sentinel Inspection Report - {asset_name}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("SentinelTitle", parent=styles["Title"], textColor=INK, fontSize=22)
    h2 = ParagraphStyle("SentinelH2", parent=styles["Heading2"], textColor=INK, spaceBefore=14)
    body = ParagraphStyle("SentinelBody", parent=styles["BodyText"], textColor=colors.HexColor("#1E293B"), leading=15)
    muted = ParagraphStyle("SentinelMuted", parent=styles["BodyText"], textColor=MUTED, fontSize=9)

    story = [
        Paragraph("SENTINEL", ParagraphStyle("Brand", parent=styles["Normal"], textColor=ACCENT, fontSize=12, spaceAfter=4)),
        Paragraph(f"Inspection Report — {escape(asset_name)}", title_style),
        Paragraph(f"{escape(inspection_title)} &nbsp;|&nbsp; Inspected: {inspected_at}", muted),
        Spacer(1, 16),
        Paragraph("Executive Summary", h2),
        Paragraph(escape(executive_summary or "No summary available."), body),
        Spacer(1, 8),
    ]

    if risk_score is not None:
        story.append(Paragraph(f"<b>Overall Risk Score:</b> {risk_score:.1f} / 100", body))

    story.append(Paragraph("Detected Defects &amp; Priority Ranking", h2))

    if defects:
        rows = [["#", "Type", "Severity", "Confidence", "Est. Cost", "Recommended Action"]]
        for i, d in enumerate(defects, start=1):
            rows.append(
                [
                    str(i),
                    d.get("damage_type", "").replace("_", " ").title(),
                    d.get("severity", "").upper(),
                    f"{(d.get('confidence') or 0) * 100:.0f}%",
                    f"${d.get('estimated_repair_cost_usd', 0):,.0f}" if d.get("estimated_repair_cost_usd") else "-",
                    (d.get("recommended_action") or "-")[:80],
                ]
            )
        table = Table(rows, colWidths=[0.3 * inch, 1.3 * inch, 0.8 * inch, 0.8 * inch, 0.9 * inch, 2.4 * inch])
        style_cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), INK),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ]
        for i, d in enumerate(defects, start=1):
            sev_color = SEVERITY_COLORS.get(d.get("severity"), colors.black)
            style_cmds.append(("TEXTCOLOR", (2, i), (2, i), sev_color))
            style_cmds.append(("FONTNAME", (2, i), (2, i), "Helvetica-Bold"))
        table.setStyle(TableStyle(style_cmds))
        story.append(table)
    else:
        story.append(Paragraph("No defects detected in this inspection.", body))

    story.append(PageBreak())
    story.append(Paragraph("Detailed Findings", h2))
    for i, d in enumerate(defects, start=1):
        story.append(Paragraph(f"{i}. {escape(d.get('title') or d.get('damage_type') or 'Finding')}", styles["Heading3"]))
        story.append(Paragraph(escape(d.get("description") or "-"), body))
        m = d.get("measurements") or {}
        if m:
            measure_str = ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in m.items())
            story.append(Paragraph(f"<i>Measurements — {escape(measure_str)}</i>", muted))
        if d.get("compliance_notes"):
            story.append(Paragraph(f"<b>Compliance:</b> {escape(d['compliance_notes'])}", body))
        story.append(Spacer(1, 10))

    doc.build(story)
    return buffer.getvalue()
