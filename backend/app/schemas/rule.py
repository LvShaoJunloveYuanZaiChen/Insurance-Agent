from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RuleStatus(str, Enum):
    """Canonical rule execution status."""

    hit = "hit"
    not_hit = "not_hit"
    insufficient_data = "insufficient_data"
    error = "error"
    skipped = "skipped"


class RuleEvidenceItem(BaseModel):
    """Resolved evidence entry attached to one rule result."""

    field: str
    value: Any = None
    missing: bool = False


class RuleResult(BaseModel):
    """Standard rule execution output structure."""

    rule_id: str
    rule_name: str
    rule_version: str
    status: RuleStatus
    severity: str
    confidence: float = Field(ge=0.0, le=1.0)
    category: str
    title: str
    summary: str
    rationale: str
    evidence: list[RuleEvidenceItem] = Field(default_factory=list)
    advice_ids: list[str] = Field(default_factory=list)
    report_slots: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
