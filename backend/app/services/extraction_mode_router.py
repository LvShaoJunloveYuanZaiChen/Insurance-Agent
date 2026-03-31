from __future__ import annotations

from app.schemas.document import ClassifiedDocument, ExtractionMode, InputDocument
from app.services.mock_extractor import mock_extractor_service
from app.services.real_extractor import real_extraction_service


class ExtractionModeRouterService:
    """Route extraction request to mock or real pipeline without changing graph topology."""

    def extract(
        self,
        *,
        mode: ExtractionMode,
        documents: list[InputDocument],
        classified_documents: list[ClassifiedDocument],
    ) -> dict:
        if mode == ExtractionMode.real:
            return real_extraction_service.extract(documents=documents, classified_documents=classified_documents)

        extracted = mock_extractor_service.extract(classified_documents)
        return {
            "extracted_fields": extracted,
            "raw_document_pages": [],
            "parsed_document_chunks": [],
            "llm_extraction_result": {"provider_name": "mock_extractor", "warnings": [], "raw_preview": None},
            "needs_human_review": False,
            "review_payload": {},
        }


extraction_mode_router_service = ExtractionModeRouterService()
