from fastapi import APIRouter

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/{case_id}")
def get_report_placeholder(case_id: str) -> dict:
    """Placeholder endpoint reserved for report retrieval from persistence layer."""

    return {
        "status": "placeholder",
        "case_id": case_id,
        "message": "report persistence will be added in stage-2",
    }
