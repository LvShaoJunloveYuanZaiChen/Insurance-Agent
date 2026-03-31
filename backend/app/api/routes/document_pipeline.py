from __future__ import annotations

from copy import deepcopy

from fastapi import APIRouter, HTTPException, Query

from app.graph.runner import graph_runner
from app.schemas.case import (
    CaseCreateRequest,
    CaseSnapshotResponse,
    DemoCasesResponse,
    ExecutionSnapshotResponse,
    ReviewRequestPayload,
    ReviewResumePayload,
    ReviewSubmitPayload,
    RunDemoCaseRequest,
    RunDemoCaseResponse,
)
from app.schemas.document import (
    ClassifyDocumentsRequest,
    ClassifyDocumentsResponse,
    ComputeDerivedFeaturesRequest,
    ComputeDerivedFeaturesResponse,
    ExtractFieldsRequest,
    ExtractFieldsResponse,
    ExtractionMode,
    InputDocument,
    RunRulesRequest,
    RunRulesResponse,
    UploadDocumentsRequest,
    UploadDocumentsResponse,
)
from app.schemas.report import GenerateReportRequest, GenerateReportResponse, RunFullGraphResponse
from app.schemas.rule import RuleResult
from app.services.case_store import case_store
from app.services.demo_case_service import demo_case_service
from app.services.derived_feature_engine import derived_feature_engine
from app.services.document_classifier import classifier_service
from app.services.document_intake import build_document_catalog
from app.services.execution_store import execution_store
from app.services.extraction_mode_router import extraction_mode_router_service
from app.services.normalizer import normalized_input_service
from app.services.report_builder import report_builder_service
from app.services.rule_engine import rule_engine_service

router = APIRouter(tags=["document-pipeline"])


def _deep_merge(base: dict, patch: dict) -> dict:
    """Deep merge helper for review field overrides."""

    output = deepcopy(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(output.get(key), dict):
            output[key] = _deep_merge(output[key], value)
        else:
            output[key] = value
    return output


@router.get("/demo-cases", response_model=DemoCasesResponse)
def list_demo_cases() -> DemoCasesResponse:
    """List built-in demo fixtures for frontend sample selector."""

    items = [demo_case_service.to_dict(item) for item in demo_case_service.list_cases()]
    return DemoCasesResponse(items=items)


@router.post("/run-demo-case", response_model=RunDemoCaseResponse)
def run_demo_case(payload: RunDemoCaseRequest) -> RunDemoCaseResponse:
    """Run one built-in demo fixture through full graph in mock mode."""

    try:
        case_payload = demo_case_service.load_case_payload(payload.case_key)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    result_state = graph_runner.run_case(case_payload, extraction_mode=ExtractionMode.mock)
    final_output = result_state.get("final_output")
    if not final_output:
        raise HTTPException(status_code=500, detail="final output missing from graph state")

    meta = next((item for item in demo_case_service.list_cases() if item.case_key == payload.case_key), None)
    expected_rule_ids = meta.expected_rule_ids if meta else []

    case_store.upsert(
        case_payload.case_id,
        {
            "status": result_state.get("status", "unknown"),
            "documents": [doc.model_dump(mode="json") for doc in case_payload.documents],
            "normalized_input": result_state.get("normalized_input", {}),
            "derived_features": result_state.get("derived_features", {}),
            "rule_results": result_state.get("rule_results", []),
            "classified_documents": result_state.get("classified_documents", []),
            "graph_state": result_state,
            "report": final_output,
            "trace": result_state.get("trace", []),
            "demo_case_key": payload.case_key,
            "execution_id": result_state.get("execution_id"),
            "thread_id": result_state.get("thread_id"),
            "extraction_mode": result_state.get("extraction_mode"),
        },
    )

    return RunDemoCaseResponse(
        case_key=payload.case_key,
        case_id=case_payload.case_id,
        status=result_state.get("status", "unknown"),
        report=final_output,
        expected_rule_ids=expected_rule_ids,
    )


@router.post("/upload", response_model=UploadDocumentsResponse)
def upload_documents(payload: UploadDocumentsRequest) -> UploadDocumentsResponse:
    """Ingest uploaded document metadata and store document catalog by case id."""

    catalog = build_document_catalog(payload.documents)
    case_store.upsert(
        payload.case_id,
        {
            "status": "uploaded",
            "user_id": payload.user_id,
            "documents": [doc.model_dump(mode="json") for doc in payload.documents],
            "document_catalog": [item.model_dump(mode="json") for item in catalog],
            "extraction_mode": ExtractionMode.mock.value,
        },
    )
    return UploadDocumentsResponse(
        case_id=payload.case_id,
        documents_count=len(catalog),
        document_catalog=catalog,
    )


@router.post("/upload-real-documents", response_model=UploadDocumentsResponse)
def upload_real_documents(payload: UploadDocumentsRequest) -> UploadDocumentsResponse:
    """Upload metadata for real-mode parsing.

    Note:
    - Current API is JSON metadata based.
    - Multipart raw-file upload can be added in stage-8.
    """

    catalog = build_document_catalog(payload.documents)
    case_store.upsert(
        payload.case_id,
        {
            "status": "uploaded_real_documents",
            "user_id": payload.user_id,
            "documents": [doc.model_dump(mode="json") for doc in payload.documents],
            "document_catalog": [item.model_dump(mode="json") for item in catalog],
            "extraction_mode": ExtractionMode.real.value,
        },
    )
    return UploadDocumentsResponse(
        case_id=payload.case_id,
        documents_count=len(catalog),
        document_catalog=catalog,
    )


@router.post("/classify-documents", response_model=ClassifyDocumentsResponse)
def classify_documents(payload: ClassifyDocumentsRequest) -> ClassifyDocumentsResponse:
    """Classify document catalog into doc type + insurance line + confidence."""

    if payload.documents:
        catalog = build_document_catalog(payload.documents)
    else:
        snapshot = case_store.get(payload.case_id)
        if snapshot is None or "documents" not in snapshot:
            raise HTTPException(status_code=404, detail="case not found or documents missing")
        docs = [InputDocument.model_validate(item) for item in snapshot["documents"]]
        catalog = build_document_catalog(docs)

    classified = classifier_service.classify_documents(catalog)
    case_store.upsert(
        payload.case_id,
        {
            "status": "documents_classified",
            "document_catalog": [item.model_dump(mode="json") for item in catalog],
            "classified_documents": [item.model_dump(mode="json") for item in classified],
        },
    )
    return ClassifyDocumentsResponse(case_id=payload.case_id, classified_documents=classified)


@router.post("/extract-fields", response_model=ExtractFieldsResponse)
def extract_fields(payload: ExtractFieldsRequest) -> ExtractFieldsResponse:
    """Run classify + mode-based extraction + normalization for one case."""

    snapshot = case_store.get(payload.case_id)

    if payload.documents:
        docs = payload.documents
        user_id = snapshot.get("user_id") if snapshot else None
    elif snapshot and snapshot.get("documents"):
        docs = [InputDocument.model_validate(item) for item in snapshot["documents"]]
        user_id = snapshot.get("user_id")
    else:
        raise HTTPException(status_code=404, detail="case not found or documents missing")

    catalog = build_document_catalog(docs)
    classified = classifier_service.classify_documents(catalog)
    routed = extraction_mode_router_service.extract(
        mode=payload.mode,
        documents=docs,
        classified_documents=classified,
    )

    extracted = routed.get("extracted_fields", {})
    normalized = normalized_input_service.normalize(
        case_id=payload.case_id,
        user_id=user_id,
        classified_documents=classified,
        extracted_fields=extracted,
    )

    normalized_payload = normalized.model_dump(mode="json")
    case_store.upsert(
        payload.case_id,
        {
            "status": "fields_extracted",
            "extraction_mode": payload.mode.value,
            "document_catalog": [item.model_dump(mode="json") for item in catalog],
            "classified_documents": [item.model_dump(mode="json") for item in classified],
            "raw_document_pages": routed.get("raw_document_pages", []),
            "parsed_document_chunks": routed.get("parsed_document_chunks", []),
            "llm_extraction_result": routed.get("llm_extraction_result", {}),
            "needs_human_review": routed.get("needs_human_review", False),
            "review_payload": routed.get("review_payload", {}),
            "extracted_fields": extracted,
            "normalized_schema": normalized_payload,
            "normalized_input": normalized_payload,
        },
    )
    return ExtractFieldsResponse(
        case_id=payload.case_id,
        extracted_fields=extracted,
        normalized_schema=normalized_payload,
    )


@router.post("/compute-derived-features", response_model=ComputeDerivedFeaturesResponse)
def compute_derived_features(payload: ComputeDerivedFeaturesRequest) -> ComputeDerivedFeaturesResponse:
    """Compute derived features from normalized input payload."""

    if payload.normalized_input is not None:
        normalized_input = payload.normalized_input
    else:
        snapshot = case_store.get(payload.case_id)
        if snapshot is None or "normalized_input" not in snapshot:
            raise HTTPException(status_code=404, detail="case not found or normalized input missing")
        normalized_input = snapshot["normalized_input"]

    derived = derived_feature_engine.compute(normalized_input)
    case_store.upsert(payload.case_id, {"status": "derived_features_ready", "derived_features": derived})
    return ComputeDerivedFeaturesResponse(case_id=payload.case_id, derived_features=derived)


@router.post("/run-rules", response_model=RunRulesResponse)
def run_rules(payload: RunRulesRequest) -> RunRulesResponse:
    """Run YAML rule packs against normalized input and derived features."""

    snapshot = case_store.get(payload.case_id) or {}

    normalized_input = payload.normalized_input if payload.normalized_input is not None else snapshot.get("normalized_input")
    if normalized_input is None:
        raise HTTPException(status_code=404, detail="normalized input missing")

    derived_features = payload.derived_features if payload.derived_features is not None else snapshot.get("derived_features")
    if derived_features is None:
        derived_features = derived_feature_engine.compute(normalized_input)

    results_payload = rule_engine_service.run(
        normalized_input=normalized_input,
        derived_features=derived_features,
        ruleset_ids=payload.ruleset_ids,
    )
    results = [RuleResult.model_validate(item) for item in results_payload]

    case_store.upsert(
        payload.case_id,
        {
            "status": "rules_executed",
            "normalized_input": normalized_input,
            "derived_features": derived_features,
            "rule_results": [item.model_dump(mode="json") for item in results],
        },
    )
    return RunRulesResponse(case_id=payload.case_id, rule_results=results)


@router.post("/generate-report", response_model=GenerateReportResponse)
def generate_report(payload: GenerateReportRequest) -> GenerateReportResponse:
    """Generate standardized report from normalized input + rule results."""

    snapshot = case_store.get(payload.case_id) or {}

    normalized_input = payload.normalized_input or snapshot.get("normalized_input")
    if normalized_input is None and isinstance(snapshot.get("graph_state"), dict):
        normalized_input = snapshot["graph_state"].get("normalized_input")
    if normalized_input is None:
        raise HTTPException(status_code=404, detail="normalized input missing")

    derived_features = payload.derived_features or snapshot.get("derived_features")
    if derived_features is None and isinstance(snapshot.get("graph_state"), dict):
        derived_features = snapshot["graph_state"].get("derived_features")
    if derived_features is None:
        derived_features = derived_feature_engine.compute(normalized_input)

    rule_results_payload = (
        [item.model_dump(mode="json") for item in payload.rule_results]
        if payload.rule_results is not None
        else snapshot.get("rule_results")
    )
    if rule_results_payload is None and isinstance(snapshot.get("graph_state"), dict):
        rule_results_payload = snapshot["graph_state"].get("rule_results")
    if rule_results_payload is None:
        rule_results_payload = rule_engine_service.run(
            normalized_input=normalized_input,
            derived_features=derived_features,
        )

    classified_documents = payload.classified_documents or snapshot.get("classified_documents") or []

    report = report_builder_service.generate(
        case_id=payload.case_id,
        normalized_input=normalized_input,
        derived_features=derived_features,
        rule_results_payload=rule_results_payload,
        classified_documents=classified_documents,
        trace=snapshot.get("trace", []),
    )

    case_store.upsert(
        payload.case_id,
        {
            "status": "report_generated",
            "normalized_input": normalized_input,
            "derived_features": derived_features,
            "rule_results": rule_results_payload,
            "report": report.model_dump(mode="json"),
        },
    )
    return GenerateReportResponse(case_id=payload.case_id, report=report)


@router.post("/run-full-graph", response_model=RunFullGraphResponse)
def run_full_graph(
    payload: CaseCreateRequest,
    mode: ExtractionMode = Query(default=ExtractionMode.mock),
    execution_id: str | None = Query(default=None),
    thread_id: str | None = Query(default=None),
) -> RunFullGraphResponse:
    """Run full graph from ingest to finalize, with mock/real mode selection."""

    run_payload = payload
    if not payload.documents:
        snapshot = case_store.get(payload.case_id) or {}
        snapshot_docs = snapshot.get("documents") or []
        if snapshot_docs:
            run_payload = CaseCreateRequest(
                case_id=payload.case_id,
                user_id=payload.user_id or snapshot.get("user_id"),
                documents=[InputDocument.model_validate(item) for item in snapshot_docs],
            )

    result_state = graph_runner.run_case(
        run_payload,
        extraction_mode=mode,
        execution_id=execution_id,
        thread_id=thread_id,
    )

    final_output = result_state.get("final_output")
    status = result_state.get("status", "unknown")

    # If run is paused for human review, emit a minimal report snapshot to keep API contract stable.
    if not final_output and status == "human_review_required":
        final_output = report_builder_service.generate(
            case_id=payload.case_id,
            normalized_input=result_state.get("normalized_input", {}),
            derived_features=result_state.get("derived_features", {}),
            rule_results_payload=result_state.get("rule_results", []),
            classified_documents=result_state.get("classified_documents", []),
            trace=result_state.get("trace", []),
        ).model_dump(mode="json")

    if not final_output:
        raise HTTPException(status_code=500, detail="final output missing from graph state")

    case_store.upsert(
        payload.case_id,
        {
            "status": status,
            "documents": [doc.model_dump(mode="json") for doc in run_payload.documents],
            "normalized_input": result_state.get("normalized_input", {}),
            "derived_features": result_state.get("derived_features", {}),
            "rule_results": result_state.get("rule_results", []),
            "classified_documents": result_state.get("classified_documents", []),
            "raw_document_pages": result_state.get("raw_document_pages", []),
            "parsed_document_chunks": result_state.get("parsed_document_chunks", []),
            "llm_extraction_result": result_state.get("llm_extraction_result", {}),
            "needs_human_review": result_state.get("needs_human_review", False),
            "review_payload": result_state.get("review_payload", {}),
            "graph_state": result_state,
            "report": final_output,
            "trace": result_state.get("trace", []),
            "execution_id": result_state.get("execution_id"),
            "thread_id": result_state.get("thread_id"),
            "extraction_mode": mode.value,
        },
    )

    return RunFullGraphResponse(
        case_id=result_state.get("case_id", run_payload.case_id),
        status=status,
        report=final_output,
        execution_id=result_state.get("execution_id"),
        thread_id=result_state.get("thread_id"),
        extraction_mode=mode.value,
        debug_trace=result_state.get("trace", []),
    )


@router.get("/executions/{execution_id}", response_model=ExecutionSnapshotResponse)
def get_execution(execution_id: str) -> ExecutionSnapshotResponse:
    """Fetch one persisted execution snapshot."""

    snapshot = execution_store.get(execution_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="execution not found")
    return ExecutionSnapshotResponse(**snapshot)


@router.get("/executions", response_model=list[ExecutionSnapshotResponse])
def list_executions(limit: int = Query(default=20, ge=1, le=100)) -> list[ExecutionSnapshotResponse]:
    """List latest persisted executions for debugging and ops visibility."""

    items = execution_store.list_recent(limit=limit)
    return [ExecutionSnapshotResponse(**item) for item in items]


@router.post("/review/request", response_model=ExecutionSnapshotResponse)
def request_review(payload: ReviewRequestPayload) -> ExecutionSnapshotResponse:
    """Mark execution as pending human review."""

    snapshot = execution_store.get(payload.execution_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="execution not found")

    state = snapshot["state"]
    state["needs_human_review"] = True
    state["status"] = "human_review_required"
    state["review_payload"] = {
        **(state.get("review_payload", {}) or {}),
        "status": "pending",
        "reason": payload.reason,
        "requested_by": payload.requested_by,
    }

    execution_store.save(
        execution_id=snapshot["execution_id"],
        thread_id=snapshot["thread_id"],
        case_id=snapshot["case_id"],
        mode=snapshot["mode"],
        status=state["status"],
        state=state,
    )
    updated = execution_store.get(payload.execution_id)
    assert updated is not None
    return ExecutionSnapshotResponse(**updated)


@router.post("/review/submit", response_model=ExecutionSnapshotResponse)
def submit_review(payload: ReviewSubmitPayload) -> ExecutionSnapshotResponse:
    """Submit human review decision and optional field overrides."""

    snapshot = execution_store.get(payload.execution_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="execution not found")

    state = snapshot["state"]

    if payload.field_overrides:
        if "normalized_input" in payload.field_overrides and isinstance(state.get("normalized_input"), dict):
            state["normalized_input"] = _deep_merge(state["normalized_input"], payload.field_overrides["normalized_input"])
            state["normalized_schema"] = state["normalized_input"]
        if "extracted_fields" in payload.field_overrides and isinstance(state.get("extracted_fields"), dict):
            state["extracted_fields"] = _deep_merge(state["extracted_fields"], payload.field_overrides["extracted_fields"])

    state["review_payload"] = {
        **(state.get("review_payload", {}) or {}),
        "status": payload.decision,
        "reviewer": payload.reviewer,
        "notes": payload.notes,
        "field_overrides": payload.field_overrides,
    }
    state["needs_human_review"] = payload.decision not in {"approved", "confirmed"}
    state["status"] = "review_submitted"

    execution_store.save(
        execution_id=snapshot["execution_id"],
        thread_id=snapshot["thread_id"],
        case_id=snapshot["case_id"],
        mode=snapshot["mode"],
        status=state["status"],
        state=state,
    )
    updated = execution_store.get(payload.execution_id)
    assert updated is not None
    return ExecutionSnapshotResponse(**updated)


@router.post("/review/resume", response_model=ExecutionSnapshotResponse)
def resume_after_review(payload: ReviewResumePayload) -> ExecutionSnapshotResponse:
    """Resume graph execution from persisted state after review submit."""

    try:
        result = graph_runner.resume_execution(payload.execution_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    snapshot = execution_store.get(payload.execution_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="execution not found after resume")

    case_store.upsert(
        snapshot["case_id"],
        {
            "status": result.get("status", "unknown"),
            "normalized_input": result.get("normalized_input", {}),
            "derived_features": result.get("derived_features", {}),
            "rule_results": result.get("rule_results", []),
            "classified_documents": result.get("classified_documents", []),
            "raw_document_pages": result.get("raw_document_pages", []),
            "parsed_document_chunks": result.get("parsed_document_chunks", []),
            "llm_extraction_result": result.get("llm_extraction_result", {}),
            "graph_state": result,
            "report": result.get("final_output", {}),
            "trace": result.get("trace", []),
            "execution_id": snapshot["execution_id"],
            "thread_id": snapshot["thread_id"],
            "extraction_mode": snapshot["mode"],
            "needs_human_review": result.get("needs_human_review", False),
            "review_payload": result.get("review_payload", {}),
        },
    )

    updated = execution_store.get(payload.execution_id)
    assert updated is not None
    return ExecutionSnapshotResponse(**updated)


@router.get("/case/{case_id}", response_model=CaseSnapshotResponse)
def get_case(case_id: str) -> CaseSnapshotResponse:
    """Fetch current in-memory case snapshot for debugging and UI preview."""

    snapshot = case_store.get(case_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="case not found")
    return CaseSnapshotResponse(case_id=case_id, status=snapshot.get("status", "unknown"), data=snapshot)
