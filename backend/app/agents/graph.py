"""The Coordinator: a LangGraph StateGraph sequencing the Sentinel agent team
over one inspection's tracked defect candidates.

    Vision -> Damage Classifier -> Measurement -> Risk Assessor
           -> Recommendation -> Compliance -> Report Writer

Each stage enriches `InspectionAnalysisState["candidates"]`; the graph is a
straight line today (no branching) but is expressed as a StateGraph so new
conditional routing — e.g. skipping Compliance when an org has no indexed
documents, or looping back to Vision on low classifier confidence — is a
local edge change rather than a rewrite.
"""
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session

from app.agents.nodes import (
    vision_agent_node,
    damage_classifier_node,
    measurement_agent_node,
    risk_assessor_node,
    recommendation_agent_node,
    compliance_agent_node,
    report_writer_node,
)
from app.agents.state import InspectionAnalysisState


def build_inspection_graph(db: Session):
    graph = StateGraph(InspectionAnalysisState)

    graph.add_node("vision_agent", vision_agent_node)
    graph.add_node("damage_classifier", damage_classifier_node)
    graph.add_node("measurement_agent", measurement_agent_node)
    graph.add_node("risk_assessor", risk_assessor_node)
    graph.add_node("recommendation_agent", recommendation_agent_node)
    graph.add_node("compliance_agent", compliance_agent_node(db))
    graph.add_node("report_writer", report_writer_node)

    graph.set_entry_point("vision_agent")
    graph.add_edge("vision_agent", "damage_classifier")
    graph.add_edge("damage_classifier", "measurement_agent")
    graph.add_edge("measurement_agent", "risk_assessor")
    graph.add_edge("risk_assessor", "recommendation_agent")
    graph.add_edge("recommendation_agent", "compliance_agent")
    graph.add_edge("compliance_agent", "report_writer")
    graph.add_edge("report_writer", END)

    return graph.compile()


def run_inspection_analysis(db: Session, initial_state: InspectionAnalysisState) -> InspectionAnalysisState:
    app_graph = build_inspection_graph(db)
    return app_graph.invoke(initial_state)
