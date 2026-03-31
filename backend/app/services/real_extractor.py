from __future__ import annotations

from app.core.settings import get_settings
from app.schemas.document import ClassifiedDocument, InputDocument
from app.services.document_text_extractor import document_text_extractor_service
from app.services.llm_field_extractor import llm_field_extractor_service


class RealExtractionService:
    """Real-mode extraction pipeline: parse text -> chunk -> LLM field extraction."""

    def extract(
        self,
        *,
        documents: list[InputDocument],
        classified_documents: list[ClassifiedDocument],
    ) -> dict:
        settings = get_settings()
        pages, chunks, parse_warnings = document_text_extractor_service.extract(
            documents=documents,
            classified_documents=classified_documents,
        )
        llm_output = llm_field_extractor_service.extract(
            provider_name=settings.llm_provider,
            chunks=chunks,
            classified_documents=classified_documents,
        )

        warnings = [*parse_warnings, *llm_output.warnings]
        extracted_fields = llm_output.extracted_fields
        missing_for_review = self._needs_review(extracted_fields=extracted_fields, warnings=warnings)

        return {
            "extracted_fields": extracted_fields,
            "raw_document_pages": [item.model_dump(mode="json") for item in pages],
            "parsed_document_chunks": [item.model_dump(mode="json") for item in chunks],
            "llm_extraction_result": {
                "provider_name": llm_output.provider_name,
                "warnings": warnings,
                "raw_preview": llm_output.raw_preview,
            },
            "needs_human_review": missing_for_review,
            "review_payload": self._build_review_payload(extracted_fields=extracted_fields, warnings=warnings, auto_flag=missing_for_review),
        }

    def _needs_review(self, *, extracted_fields: dict, warnings: list[str]) -> bool:
        """Auto-flag for human review when critical fields are missing or parser/provider warnings exist."""

        product_name = extracted_fields.get("product", {}).get("name")
        product_type = extracted_fields.get("product", {}).get("product_type")
        if not product_name or product_type in (None, "", "unknown"):
            return True
        if self._missing_product_critical_fields(extracted_fields=extracted_fields, product_type=str(product_type)):
            return True
        return len(warnings) > 0

    def _missing_product_critical_fields(self, *, extracted_fields: dict, product_type: str) -> bool:
        required_paths: dict[str, list[str]] = {
            "auto": [
                "auto.third_party_liability.is_insured",
                "auto.third_party_liability.limit",
            ],
            "critical_illness": [
                "coverage.critical_illness.has_mild",
                "coverage.critical_illness.has_moderate",
            ],
            "million_medical": [
                "coverage.medical.has_external_drug",
                "coverage.medical.has_outpatient_special_drug",
            ],
            "annuity_or_wealth": [
                "cash_value.year_5",
                "benefit.guaranteed_amount",
                "benefit.non_guaranteed_amount",
            ],
            "term_life": [
                "product.coverage_end_age",
            ],
            "accident": [
                "exclusions.key_exclusions",
            ],
        }
        paths = required_paths.get(product_type, [])
        if not paths:
            return False
        for path in paths:
            value, found = self._path_get(extracted_fields, path)
            if not found or value in (None, "", [], {}):
                return True
        return False

    def _path_get(self, data: dict, path: str) -> tuple[object | None, bool]:
        current: object = data
        for key in path.split("."):
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None, False
        return current, True

    def _build_review_payload(self, *, extracted_fields: dict, warnings: list[str], auto_flag: bool) -> dict:
        if not auto_flag:
            return {}
        return {
            "status": "pending",
            "reason": "critical_fields_missing_or_parser_warning",
            "warnings": warnings,
            "missing_candidates": [
                path for path, value in [
                    ("product.name", extracted_fields.get("product", {}).get("name")),
                    ("product.product_type", extracted_fields.get("product", {}).get("product_type")),
                ]
                if value in (None, "", "unknown")
            ],
            "field_overrides": {},
        }


real_extraction_service = RealExtractionService()
