# ai-agent/graph/rca_graph.py

import uuid

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from graph.state import IncidentState
from langchain.agents import create_openai_tools_agent
from langchain.agents import AgentExecutor
from agents.log_analyzer import build_log_analyzer

from agents.metric_correlator import build_metric_correlator
from agents.summary_writer import build_summary_chain


def log_analysis_node(state):
    result = build_log_analyzer().invoke(
        {
            "incident_id": state["incident_id"],
            "logs": state["logs"],
        }
    )

    return {
        "log_findings": [result.get("output", "")],
        "graph_trace": ["log_analysis"],
    }


def metric_correlation_node(state):
    result = build_metric_correlator().invoke(
        {
            "incident_id": state["incident_id"],
            "metrics": state.get("metrics", ""),
        }
    )

    return {
        "metric_findings": [result.get("output", "")],
        "graph_trace": ["metric_correlation"],
    }


def human_review_node(state):
    token = str(uuid.uuid4())

    return {
        "human_approval_required": True,
        "approval_token": token,
        "graph_trace": [
            f"human_review: paused token={token}"
        ],
    }


def summary_node(state):
    result = build_summary_chain().invoke(
        {
            "incident_id": state["incident_id"],
            "log_findings": "\n".join(
                state.get("log_findings", [])
            ),
            "metric_findings": "\n".join(
                state.get("metric_findings", [])
            ),
        }
    )

    return {
        **result,
        "human_approval_required": False,
        "graph_trace": ["summary: done"],
    }


def route(state):
    if state.get("human_approved") is True:
        return "approved"

    if state.get("human_approved") is False:
        return "rejected"

    return "waiting"


def build_rca_graph():
    b = StateGraph(IncidentState)

    b.add_node("log_analysis", log_analysis_node)
    b.add_node(
        "metric_correlation",
        metric_correlation_node,
    )
    b.add_node("human_review", human_review_node)
    b.add_node("summary_writer", summary_node)

    b.set_entry_point("log_analysis")

    b.add_edge(
        "log_analysis",
        "metric_correlation",
    )

    b.add_edge(
        "metric_correlation",
        "human_review",
    )

    b.add_conditional_edges(
        "human_review",
        route,
        {
            "approved": "summary_writer",
            "waiting": END,
            "rejected": END,
        },
    )

    b.add_edge("summary_writer", END)

    return b.compile(
        checkpointer=MemorySaver(),
        interrupt_before=["summary_writer"],
    )