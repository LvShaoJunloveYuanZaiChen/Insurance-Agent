from fastapi import APIRouter

from app.graph.runner import graph_runner
from app.schemas.case import CaseCreateRequest, CaseRunResponse
from app.services.case_store import case_store

router = APIRouter(prefix="/cases", tags=["cases"])


@router.post("/run", response_model=CaseRunResponse)
def run_case(payload: CaseCreateRequest) -> CaseRunResponse:
    """Run one case through full LangGraph and persist standardized report."""

    result_state = graph_runner.run_case(payload)
    final_output = result_state.get("final_output") or result_state.get("report_payload", {})

    case_store.upsert(
        payload.case_id,
        {
            "status": result_state.get("status", "unknown"),
            "documents": [doc.model_dump(mode="json") for doc in payload.documents],
            "graph_state": result_state,
            "report": final_output,
            "trace": result_state.get("trace", []),
        },
    )

    return CaseRunResponse(
        case_id=result_state.get("case_id", payload.case_id),
        status=result_state.get("status", "unknown"),
        report=final_output,
        debug_trace=result_state.get("trace", []),
    )
