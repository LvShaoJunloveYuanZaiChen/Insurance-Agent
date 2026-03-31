from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.rule import RuleResult


class ReportMeta(BaseModel):
    """Metadata for final report payload."""

    case_id: str
    generated_at: datetime
    schema_version: str = Field(default="report-v0.1")


class InputSummary(BaseModel):
    """Input-level summary for quick report context."""

    document_count: int
    document_types: list[str] = Field(default_factory=list)
    material_completeness_score: float | None = None
    material_flags: list[str] = Field(default_factory=list)
    detected_product_types: list[str] = Field(default_factory=list)


class RuleExecutionSummary(BaseModel):
    """Rule execution metrics for backend and frontend dashboards."""

    total_rules_loaded: int
    total_rules_executed: int
    hit_count: int
    not_hit_count: int
    insufficient_data_count: int
    error_count: int
    high_risk_hit_count: int
    medium_risk_hit_count: int
    low_risk_hit_count: int


class RecommendedAction(BaseModel):
    """Action suggestion aggregated from hit rules."""

    advice_id: str
    title: str
    description: str
    urgency: str
    source_rule_ids: list[str] = Field(default_factory=list)


class EvidenceIndexItem(BaseModel):
    """Evidence index entry for drilldown view."""

    rule_id: str
    evidence_field: str
    value: Any = None
    doc_name: str | None = None
    page: int | None = None
    snippet: str | None = None
    formula: str | None = None
    inputs: list[str] = Field(default_factory=list)
    derived_explanation: str | None = None


class ReportViews(BaseModel):
    """Page-level report views consumed by frontend pages."""

    executive_summary: dict[str, Any] = Field(default_factory=dict)
    risk_summary: dict[str, Any] = Field(default_factory=dict)
    top_3_risks: list[dict[str, Any]] = Field(default_factory=list)
    universal_review: dict[str, Any] = Field(default_factory=dict)
    product_special_review: dict[str, Any] = Field(default_factory=dict)
    mis_selling_review: dict[str, Any] = Field(default_factory=dict)
    action_suggestions: list[RecommendedAction] = Field(default_factory=list)
    evidence_index: list[EvidenceIndexItem] = Field(default_factory=list)


class ReportOutput(BaseModel):
    """Final standardized report output."""

    meta: ReportMeta
    input_summary: InputSummary
    rule_execution_summary: RuleExecutionSummary
    rule_results: list[RuleResult] = Field(default_factory=list)
    aggregations: dict[str, Any] = Field(default_factory=dict)
    report_views: ReportViews
    debug: dict[str, Any] = Field(default_factory=dict)


class GenerateReportRequest(BaseModel):
    """Request to build report from normalized input and rule outputs."""

    case_id: str
    normalized_input: dict[str, Any] | None = None
    derived_features: dict[str, Any] | None = None
    rule_results: list[RuleResult] | None = None
    classified_documents: list[dict[str, Any]] | None = None


class GenerateReportResponse(BaseModel):
    """Response containing standardized report output."""

    case_id: str
    report: ReportOutput


class RunFullGraphResponse(BaseModel):
    """Response after full graph execution from ingest to finalize."""

    case_id: str
    status: str
    report: ReportOutput
    execution_id: str | None = None
    thread_id: str | None = None
    extraction_mode: str | None = None
    debug_trace: list[str] = Field(default_factory=list)
