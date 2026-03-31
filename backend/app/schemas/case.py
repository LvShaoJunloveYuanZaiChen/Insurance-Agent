from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.document import InputDocument
from app.schemas.report import ReportOutput


class CaseCreateRequest(BaseModel):
    """Request payload to trigger one graph run for an insurance case."""

    case_id: str = Field(..., description="Business case id for one insurance review")
    user_id: str | None = Field(default=None)
    documents: list[InputDocument] = Field(default_factory=list)


class CaseRunResponse(BaseModel):
    """Response after graph execution."""

    case_id: str
    status: str
    report: ReportOutput
    debug_trace: list[str] = Field(default_factory=list)


class CaseSnapshotResponse(BaseModel):
    """Response payload for retrieving in-memory case snapshot."""

    case_id: str
    status: str
    data: dict


class DemoCaseMetaResponse(BaseModel):
    """One built-in demo case entry for frontend sample selector."""

    case_key: str
    title: str
    insurance_line: str
    description: str
    fixture_file: str
    expected_rule_ids: list[str] = Field(default_factory=list)


class DemoCasesResponse(BaseModel):
    """List response for demo case catalog endpoint."""

    items: list[DemoCaseMetaResponse] = Field(default_factory=list)


class RunDemoCaseRequest(BaseModel):
    """Request payload to run one built-in demo fixture through full graph."""

    case_key: str


class RunDemoCaseResponse(BaseModel):
    """Response containing selected demo metadata and report payload."""

    case_key: str
    case_id: str
    status: str
    report: ReportOutput
    expected_rule_ids: list[str] = Field(default_factory=list)


class ExecutionSnapshotResponse(BaseModel):
    """Execution snapshot payload loaded from persistence store."""

    execution_id: str
    thread_id: str
    case_id: str
    mode: str
    status: str
    state: dict
    created_at: str
    updated_at: str


class ReviewRequestPayload(BaseModel):
    """Create or update human review request for an execution."""

    execution_id: str
    reason: str
    requested_by: str = "system"


class ReviewSubmitPayload(BaseModel):
    """Submit review decision for a paused execution."""

    execution_id: str
    reviewer: str
    decision: str = Field(description="approved | rejected | need_more_materials")
    notes: str | None = None
    field_overrides: dict = Field(default_factory=dict)


class ReviewResumePayload(BaseModel):
    """Resume graph execution after review submission."""

    execution_id: str


class LegacyReviewReport(BaseModel):
    """Deprecated legacy report model retained for compatibility docs only."""

    case_id: str
    generated_at: datetime
