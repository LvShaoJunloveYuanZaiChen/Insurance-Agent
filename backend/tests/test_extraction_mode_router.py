from app.schemas.document import (
    ClassifiedDocument,
    DocumentType,
    ExtractionMode,
    InsuranceLine,
    InputDocument,
    SourceKind,
)
from app.services.extraction_mode_router import extraction_mode_router_service
from app.services.real_extractor import real_extraction_service


def _build_input_doc() -> InputDocument:
    return InputDocument(
        document_id="doc-1",
        filename="wealth_policy.txt",
        mime_type="text/plain",
        content_text="annual premium 2000 and sum assured 500000",
        source_kind=SourceKind.upload,
    )


def _build_classified() -> ClassifiedDocument:
    return ClassifiedDocument(
        document_id="doc-1",
        filename="wealth_policy.txt",
        mime_type="text/plain",
        text_preview="annual premium 2000",
        doc_type=DocumentType.policy_contract,
        insurance_line_guess=InsuranceLine.annuity_or_wealth,
        confidence=0.9,
        is_primary=True,
        source_kind=SourceKind.upload,
    )


def test_extraction_mode_router_mock_mode():
    result = extraction_mode_router_service.extract(
        mode=ExtractionMode.mock,
        documents=[_build_input_doc()],
        classified_documents=[_build_classified()],
    )

    assert "extracted_fields" in result
    assert result["llm_extraction_result"]["provider_name"] == "mock_extractor"


def test_extraction_mode_router_real_mode():
    result = extraction_mode_router_service.extract(
        mode=ExtractionMode.real,
        documents=[_build_input_doc()],
        classified_documents=[_build_classified()],
    )

    assert "extracted_fields" in result
    assert "llm_extraction_result" in result
    assert result["llm_extraction_result"]["provider_name"] in {
        "mock_heuristic",
        "openai_compatible",
        "openai_compatible_stub",
        "stub_real",
    }


def test_real_extractor_marks_unknown_product_type_for_review():
    assert real_extraction_service._needs_review(
        extracted_fields={
            "product": {
                "name": "Extracted Product",
                "product_type": "unknown",
            }
        },
        warnings=[],
    )


def test_real_extractor_marks_sparse_auto_payload_for_review():
    assert real_extraction_service._needs_review(
        extracted_fields={
            "product": {
                "name": "Extracted Product",
                "product_type": "auto",
            },
            "coverage": {"general": {"waiting_period_days": 0}},
        },
        warnings=[],
    )
