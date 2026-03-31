from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class FieldStatus(str, Enum):
    """Canonical status for normalized field lifecycle."""

    extracted = "extracted"
    inferred = "inferred"
    missing = "missing"
    not_applicable = "not_applicable"


class EvidenceSource(BaseModel):
    """Reusable evidence reference for any extracted or normalized field.

    This structure is shared across all namespaces so downstream rule engine and
    report pages can resolve where one value came from.
    """

    document_id: str | None = Field(default=None)
    filename: str | None = Field(default=None)
    page: int | None = Field(default=None)
    quote: str | None = Field(default=None)
    source_kind: str = Field(default="document")


class FieldValue(BaseModel):
    """Unified wrapper for normalized leaf fields.

    Every leaf value should use this wrapper so rule and feature engines can rely
    on a stable interface regardless of insurance line or document source.
    """

    value: Any = Field(default=None)
    display_value: str | None = Field(default=None)
    unit: str | None = Field(default=None)
    source: list[EvidenceSource] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    status: FieldStatus = Field(default=FieldStatus.missing)


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    service: str
    version: str
