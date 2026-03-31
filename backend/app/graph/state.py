from __future__ import annotations

from datetime import datetime, timezone
from operator import add
from typing import Annotated, Any
from typing_extensions import TypedDict

from app.schemas.document import ExtractionMode, InputDocument


class AgentState(TypedDict, total=False):
    """Unified mutable state shared by LangGraph nodes.

    Why keep both extracted and normalized layers:
    - `extracted_fields` stores raw extractor output and model-native keys.
    - `normalized_schema` stores canonical shape required by feature/rule engines.
    Mixing these layers would blur data lineage and make debugging impossible when
    normalization rules evolve.
    """

    case_id: str
    user_id: str | None
    documents: list[InputDocument]
    extraction_mode: ExtractionMode

    # Execution/checkpoint identifiers.
    execution_id: str
    thread_id: str
    resume_from: str

    # Ingest/classification artifacts.
    document_catalog: list[dict[str, Any]]
    classified_documents: list[dict[str, Any]]
    raw_document_pages: list[dict[str, Any]]
    parsed_document_chunks: list[dict[str, Any]]

    # Raw extraction layer (kept for traceability and model tuning).
    extracted_fields: dict[str, Any]
    llm_extraction_result: dict[str, Any]

    # Canonical normalized layer for downstream engines.
    normalized_schema: dict[str, Any]
    normalized_input: dict[str, Any]

    derived_features: dict[str, Any]
    rule_results: list[dict[str, Any]]
    report_aggregations: dict[str, Any]
    report_views: dict[str, Any]
    report_payload: dict[str, Any]
    final_output: dict[str, Any]

    status: str
    errors: list[str]
    trace: Annotated[list[str], add]
    needs_human_review: bool
    review_payload: dict[str, Any]
    checkpoint_meta: dict[str, Any]
    meta: dict[str, Any]


def build_initial_state(
    *,
    case_id: str,
    user_id: str | None,
    documents: list[InputDocument],
    extraction_mode: ExtractionMode,
    execution_id: str,
    thread_id: str,
    resume_from: str = "ingest_documents",
) -> AgentState:
    """Build initial state consumed by graph.invoke()."""

    return AgentState(
        case_id=case_id,
        user_id=user_id,
        documents=documents,
        extraction_mode=extraction_mode,
        execution_id=execution_id,
        thread_id=thread_id,
        resume_from=resume_from,
        document_catalog=[],
        classified_documents=[],
        raw_document_pages=[],
        parsed_document_chunks=[],
        extracted_fields={},
        llm_extraction_result={},
        normalized_schema={},
        normalized_input={},
        derived_features={},
        rule_results=[],
        report_aggregations={},
        report_views={},
        report_payload={},
        final_output={},
        status="created",
        errors=[],
        needs_human_review=False,
        review_payload={},
        checkpoint_meta={},
        trace=[f"case:{case_id}:initialized"],
        meta={
            "started_at": datetime.now(timezone.utc).isoformat(),
            "current_node": "init",
        },
    )
