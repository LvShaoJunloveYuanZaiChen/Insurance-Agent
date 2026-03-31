from fastapi import APIRouter

from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Basic liveness probe endpoint."""

    return HealthResponse(status="ok", service="insurance-agent-backend", version="0.1.0")
