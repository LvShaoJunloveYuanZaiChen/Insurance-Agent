from __future__ import annotations

from app.graph.state import AgentState
from app.schemas.document import ClassifiedDocument, DocumentCatalogItem, ExtractionMode, InputDocument
from app.services.derived_feature_engine import derived_feature_engine
from app.services.document_classifier import classifier_service
from app.services.document_intake import build_document_catalog
from app.services.extraction_mode_router import extraction_mode_router_service
from app.services.normalizer import normalized_input_service
from app.services.report_aggregation_service import report_aggregation_service
from app.services.report_builder import report_builder_service
from app.services.rule_engine import rule_engine_service


def entry_router(state: AgentState) -> dict:
    """Entry node for start/resume orchestration.

    Reads:
    - state.resume_from
    - state.execution_id
    - state.thread_id

    Writes:
    - state.trace
    - state.meta.current_node
    """

    return {
        "trace": [f"node:entry_router:resume_from:{state.get('resume_from', 'ingest_documents')}"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "entry_router",
        },
    }


def ingest_documents(state: AgentState) -> dict:
    """Node 1: ingest input documents into canonical catalog format.

    Reads:
    - state.documents

    Writes:
    - state.document_catalog
    - state.status
    - state.trace
    """

    catalog_models = build_document_catalog(state.get("documents", []))
    return {
        "document_catalog": [item.model_dump() for item in catalog_models],
        "status": "documents_ingested",
        "trace": ["node:ingest_documents:ok"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "ingest_documents",
        },
    }


def classify_documents(state: AgentState) -> dict:
    """Node 2: classify documents via dedicated classifier service.

    Reads:
    - state.document_catalog

    Writes:
    - state.classified_documents
    - state.status
    - state.trace
    """

    catalog = [DocumentCatalogItem.model_validate(item) for item in state.get("document_catalog", [])]
    classified = classifier_service.classify_documents(catalog)

    return {
        "classified_documents": [doc.model_dump() for doc in classified],
        "status": "documents_classified",
        "trace": ["node:classify_documents:ok"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "classify_documents",
        },
    }


def extract_fields(state: AgentState) -> dict:
    """Node 3: extract raw fields via mode router.

    Reads:
    - state.classified_documents
    - state.documents
    - state.extraction_mode

    Writes:
    - state.extracted_fields
    - state.raw_document_pages
    - state.parsed_document_chunks
    - state.llm_extraction_result
    - state.needs_human_review
    - state.review_payload
    - state.status
    - state.trace
    """

    classified = [ClassifiedDocument.model_validate(item) for item in state.get("classified_documents", [])]
    input_documents = [
        InputDocument.model_validate(item.model_dump() if hasattr(item, "model_dump") else item)
        for item in state.get("documents", [])
    ]
    mode = ExtractionMode(state.get("extraction_mode", ExtractionMode.mock))

    routed = extraction_mode_router_service.extract(
        mode=mode,
        documents=input_documents,
        classified_documents=classified,
    )
    return {
        "extracted_fields": routed.get("extracted_fields", {}),
        "raw_document_pages": routed.get("raw_document_pages", []),
        "parsed_document_chunks": routed.get("parsed_document_chunks", []),
        "llm_extraction_result": routed.get("llm_extraction_result", {}),
        "needs_human_review": routed.get("needs_human_review", False),
        "review_payload": routed.get("review_payload", {}),
        "status": "fields_extracted",
        "trace": [f"node:extract_fields:ok:mode:{mode.value}"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "extract_fields",
        },
    }


def normalize_schema(state: AgentState) -> dict:
    """Node 4: normalize raw extracted fields to full canonical schema.

    Reads:
    - state.case_id
    - state.user_id
    - state.classified_documents
    - state.extracted_fields

    Writes:
    - state.normalized_schema
    - state.normalized_input
    - state.status
    - state.trace
    """

    classified = [ClassifiedDocument.model_validate(item) for item in state.get("classified_documents", [])]
    normalized_model = normalized_input_service.normalize(
        case_id=state.get("case_id", ""),
        user_id=state.get("user_id"),
        classified_documents=classified,
        extracted_fields=state.get("extracted_fields", {}),
    )
    normalized_payload = normalized_model.model_dump(mode="json")

    return {
        "normalized_schema": normalized_payload,
        "normalized_input": normalized_payload,
        "status": "schema_normalized",
        "trace": ["node:normalize_schema:ok"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "normalize_schema",
        },
    }


def human_review(state: AgentState) -> dict:
    """Human review hold node.

    Reads:
    - state.needs_human_review
    - state.review_payload

    Writes:
    - state.status
    - state.trace

    Behavior:
    - pending: stop graph and wait for review submit + resume API.
    - approved: continue to derived/rules/report path.
    """

    payload = state.get("review_payload", {}) or {}
    review_status = payload.get("status", "pending")
    if review_status in {"approved", "confirmed"}:
        return {
            "needs_human_review": False,
            "status": "human_review_approved",
            "trace": ["node:human_review:approved"],
            "meta": {
                **(state.get("meta") or {}),
                "current_node": "human_review",
            },
        }

    return {
        "needs_human_review": True,
        "status": "human_review_required",
        "trace": ["node:human_review:pending"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "human_review",
        },
    }


def compute_derived_features(state: AgentState) -> dict:
    """Node 5: compute derived features via dedicated feature engine."""

    normalized_input = state.get("normalized_input", {})
    derived = derived_feature_engine.compute(normalized_input)

    return {
        "derived_features": derived,
        "status": "derived_features_ready",
        "trace": ["node:compute_derived_features:ok"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "compute_derived_features",
        },
    }


def run_rules(state: AgentState) -> dict:
    """Node 6: run YAML-configured rule engine."""

    results = rule_engine_service.run(
        normalized_input=state.get("normalized_input", {}),
        derived_features=state.get("derived_features", {}),
    )

    return {
        "rule_results": results,
        "status": "rules_executed",
        "trace": ["node:run_rules:ok"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "run_rules",
        },
    }


def aggregate_report(state: AgentState) -> dict:
    """Node 7: build aggregation and view-ready report sections."""

    normalized_input = state.get("normalized_input", {})
    classified_documents = state.get("classified_documents", [])
    rule_results_payload = state.get("rule_results", [])

    input_summary_dict = report_aggregation_service.build_input_summary(
        normalized_input=normalized_input,
        classified_documents=classified_documents,
    )
    from app.schemas.rule import RuleResult
    from app.schemas.report import InputSummary, RuleExecutionSummary

    rule_results = [RuleResult.model_validate(item) for item in rule_results_payload]
    execution_summary_dict = report_aggregation_service.build_rule_execution_summary(rule_results)
    aggregations = report_aggregation_service.build_aggregations(
        rule_results=rule_results,
        input_summary=input_summary_dict,
    )
    evidence_index = report_builder_service.build_evidence_index(
        rule_results=rule_results,
        normalized_input=normalized_input,
        derived_features=state.get("derived_features", {}),
        classified_documents=classified_documents,
    )
    views = report_builder_service.build_report_views(
        input_summary=InputSummary.model_validate(input_summary_dict),
        execution_summary=RuleExecutionSummary.model_validate(execution_summary_dict),
        aggregations=aggregations,
        evidence_index=evidence_index,
    )

    report_payload = {
        "input_summary": input_summary_dict,
        "rule_execution_summary": execution_summary_dict,
        "rule_results": rule_results_payload,
        "aggregations": aggregations,
        "report_views": views.model_dump(mode="json"),
    }

    return {
        "report_aggregations": aggregations,
        "report_views": views.model_dump(mode="json"),
        "report_payload": report_payload,
        "status": "report_aggregated",
        "trace": ["node:aggregate_report:ok"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "aggregate_report",
        },
    }


def finalize_output(state: AgentState) -> dict:
    """Node 8: assemble final standardized report payload."""

    draft = state.get("report_payload", {})
    final_report = report_builder_service.compose_final_output(
        case_id=state.get("case_id", ""),
        input_summary=draft.get("input_summary", {}),
        rule_execution_summary=draft.get("rule_execution_summary", {}),
        rule_results_payload=draft.get("rule_results", []),
        aggregations=draft.get("aggregations", {}),
        report_views_payload=draft.get("report_views", {}),
        derived_features=state.get("derived_features", {}),
        trace=state.get("trace", []),
    ).model_dump(mode="json")

    return {
        "final_output": final_report,
        "report_payload": final_report,
        "status": "completed",
        "trace": ["node:finalize_output:completed"],
        "meta": {
            **(state.get("meta") or {}),
            "current_node": "finalize_output",
        },
    }
