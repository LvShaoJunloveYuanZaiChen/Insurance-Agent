from langgraph.graph import END, START, StateGraph

from app.graph.nodes.workflow import (
    aggregate_report,
    classify_documents,
    compute_derived_features,
    entry_router,
    extract_fields,
    finalize_output,
    human_review,
    ingest_documents,
    normalize_schema,
    run_rules,
)
from app.graph.state import AgentState


def _route_entry(state: AgentState) -> str:
    """Route START to target node for fresh run or resume run."""

    target = state.get("resume_from", "ingest_documents")
    allowed = {
        "ingest_documents",
        "classify_documents",
        "extract_fields",
        "normalize_schema",
        "human_review",
        "compute_derived_features",
        "run_rules",
        "aggregate_report",
        "finalize_output",
    }
    return target if target in allowed else "ingest_documents"


def _route_after_normalize(state: AgentState) -> str:
    """Branch to human review if extractor marked review requirement."""

    return "human_review" if state.get("needs_human_review", False) else "compute_derived_features"


def _route_after_human_review(state: AgentState) -> str:
    """Continue only when review is approved; otherwise end and wait for resume API."""

    payload = state.get("review_payload", {}) or {}
    return "compute_derived_features" if payload.get("status") in {"approved", "confirmed"} else "await_review_end"


def build_workflow_graph(*, checkpointer=None):
    """Build the insurance review workflow graph.

    Why StateGraph instead of plain function chaining:
    - explicit shared state contract and node boundaries.
    - easy branching for human-review or resume flow.
    - deterministic node outputs for debugging and replay.

    `checkpointer` is optional so tests can run without persistence backend,
    while runtime can pass InMemorySaver/SQLite-style implementations.
    """

    builder = StateGraph(AgentState)

    builder.add_node("entry_router", entry_router)
    builder.add_node("ingest_documents", ingest_documents)
    builder.add_node("classify_documents", classify_documents)
    builder.add_node("extract_fields", extract_fields)
    builder.add_node("normalize_schema", normalize_schema)
    builder.add_node("human_review", human_review)
    builder.add_node("compute_derived_features", compute_derived_features)
    builder.add_node("run_rules", run_rules)
    builder.add_node("aggregate_report", aggregate_report)
    builder.add_node("finalize_output", finalize_output)

    builder.add_edge(START, "entry_router")
    builder.add_conditional_edges(
        "entry_router",
        _route_entry,
        {
            "ingest_documents": "ingest_documents",
            "classify_documents": "classify_documents",
            "extract_fields": "extract_fields",
            "normalize_schema": "normalize_schema",
            "human_review": "human_review",
            "compute_derived_features": "compute_derived_features",
            "run_rules": "run_rules",
            "aggregate_report": "aggregate_report",
            "finalize_output": "finalize_output",
        },
    )

    builder.add_edge("ingest_documents", "classify_documents")
    builder.add_edge("classify_documents", "extract_fields")
    builder.add_edge("extract_fields", "normalize_schema")
    builder.add_conditional_edges(
        "normalize_schema",
        _route_after_normalize,
        {
            "human_review": "human_review",
            "compute_derived_features": "compute_derived_features",
        },
    )
    builder.add_conditional_edges(
        "human_review",
        _route_after_human_review,
        {
            "compute_derived_features": "compute_derived_features",
            "await_review_end": END,
        },
    )
    builder.add_edge("compute_derived_features", "run_rules")
    builder.add_edge("run_rules", "aggregate_report")
    builder.add_edge("aggregate_report", "finalize_output")
    builder.add_edge("finalize_output", END)

    if checkpointer is not None:
        return builder.compile(checkpointer=checkpointer)
    return builder.compile()
