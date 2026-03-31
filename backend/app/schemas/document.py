from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field
from app.schemas.rule import RuleResult
from app.schemas.report import GenerateReportRequest, GenerateReportResponse, RunFullGraphResponse


class DocumentType(str, Enum):
    """Supported document categories."""

    policy_contract = "policy_contract"
    proposal_form = "proposal_form"
    product_brochure = "product_brochure"
    sales_script = "sales_script"
    chat_record = "chat_record"
    premium_notice = "premium_notice"
    unknown = "unknown"


class InsuranceLine(str, Enum):
    """Insurance lines supported in current phase."""

    million_medical = "million_medical"
    critical_illness = "critical_illness"
    accident = "accident"
    term_life = "term_life"
    annuity_or_wealth = "annuity_or_wealth"
    auto = "auto"
    unknown = "unknown"


class SourceKind(str, Enum):
    """Origin of the document content."""

    upload = "upload"
    ocr = "ocr"
    chat = "chat"
    manual = "manual"


class ExtractionMode(str, Enum):
    """Extraction runtime mode.

    - mock: existing deterministic extractor for demo and regression baseline.
    - real: real document parsing + OCR adapter + LLM field extractor pipeline.
    """

    mock = "mock"
    real = "real"


class InputDocument(BaseModel):
    """Inbound document payload from client or test fixtures."""

    document_id: str = Field(...)
    filename: str = Field(...)
    mime_type: str = Field(default="application/pdf")
    content_text: str | None = Field(default=None)
    local_path: str | None = Field(default=None, description="Optional local absolute/relative path for real mode parsing.")
    source_kind: SourceKind = Field(default=SourceKind.upload)


class DocumentCatalogItem(BaseModel):
    """Standardized document metadata after ingest node."""

    document_id: str
    filename: str
    mime_type: str
    text_preview: str
    source_kind: SourceKind


class ClassifiedDocument(BaseModel):
    """Document classification output used by extractor and normalizer."""

    document_id: str
    filename: str
    mime_type: str
    text_preview: str
    doc_type: DocumentType
    insurance_line_guess: InsuranceLine
    confidence: float = Field(ge=0.0, le=1.0)
    is_primary: bool = Field(default=False)
    source_kind: SourceKind


class RawDocumentPage(BaseModel):
    """Raw page-level text parsed from PDF/image/text sources."""

    document_id: str
    filename: str
    page_number: int
    text: str
    snippet: str
    parser_name: str
    source_kind: SourceKind


class ParsedDocumentChunk(BaseModel):
    """Chunked text segment ready for LLM extraction."""

    chunk_id: str
    document_id: str
    filename: str
    page_number: int
    text: str


class UploadDocumentsRequest(BaseModel):
    """API payload for upload metadata ingestion."""

    case_id: str
    user_id: str | None = None
    documents: list[InputDocument] = Field(default_factory=list)


class UploadDocumentsResponse(BaseModel):
    """Response after ingesting document metadata."""

    case_id: str
    documents_count: int
    document_catalog: list[DocumentCatalogItem]


class ClassifyDocumentsRequest(BaseModel):
    """API payload to classify documents."""

    case_id: str
    documents: list[InputDocument] | None = None


class ClassifyDocumentsResponse(BaseModel):
    """Classification API response."""

    case_id: str
    classified_documents: list[ClassifiedDocument]


class ExtractFieldsRequest(BaseModel):
    """API payload for extraction endpoint."""

    case_id: str
    documents: list[InputDocument] | None = None
    mode: ExtractionMode = Field(default=ExtractionMode.mock)


class ExtractFieldsResponse(BaseModel):
    """Extraction API response with both raw and normalized payloads."""

    case_id: str
    extracted_fields: dict[str, Any]
    normalized_schema: dict[str, Any]


class ComputeDerivedFeaturesRequest(BaseModel):
    """API payload for derived feature computation."""

    case_id: str
    normalized_input: dict[str, Any] | None = None


class ComputeDerivedFeaturesResponse(BaseModel):
    """Derived feature API response."""

    case_id: str
    derived_features: dict[str, Any]


class RunRulesRequest(BaseModel):
    """API payload for YAML rule execution."""

    case_id: str
    normalized_input: dict[str, Any] | None = None
    derived_features: dict[str, Any] | None = None
    ruleset_ids: list[str] | None = None


class RunRulesResponse(BaseModel):
    """Rule execution API response."""

    case_id: str
    rule_results: list[RuleResult]


__all__ = [
    "DocumentType",
    "InsuranceLine",
    "SourceKind",
    "ExtractionMode",
    "InputDocument",
    "DocumentCatalogItem",
    "ClassifiedDocument",
    "RawDocumentPage",
    "ParsedDocumentChunk",
    "UploadDocumentsRequest",
    "UploadDocumentsResponse",
    "ClassifyDocumentsRequest",
    "ClassifyDocumentsResponse",
    "ExtractFieldsRequest",
    "ExtractFieldsResponse",
    "ComputeDerivedFeaturesRequest",
    "ComputeDerivedFeaturesResponse",
    "RunRulesRequest",
    "RunRulesResponse",
    "GenerateReportRequest",
    "GenerateReportResponse",
    "RunFullGraphResponse",
]
