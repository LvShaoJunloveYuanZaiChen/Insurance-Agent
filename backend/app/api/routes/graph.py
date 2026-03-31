from fastapi import APIRouter

router = APIRouter(prefix="/graph", tags=["graph"])


@router.post("/run")
def run_graph_placeholder() -> dict:
    """Placeholder endpoint reserved for advanced graph execution control."""

    return {"status": "placeholder", "message": "use /api/v1/cases/run in stage-1"}
