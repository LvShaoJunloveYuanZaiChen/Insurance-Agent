from app.schemas.document import ClassifiedDocument, DocumentType, InsuranceLine, ParsedDocumentChunk, SourceKind
from app.services.llm_field_extractor import llm_field_extractor_service


def _classified() -> list[ClassifiedDocument]:
    return [
        ClassifiedDocument(
            document_id="doc-1",
            filename="policy.txt",
            mime_type="text/plain",
            text_preview="non guaranteed renewal",
            doc_type=DocumentType.policy_contract,
            insurance_line_guess=InsuranceLine.term_life,
            confidence=0.9,
            is_primary=True,
            source_kind=SourceKind.upload,
        )
    ]


def _chunks() -> list[ParsedDocumentChunk]:
    return [
        ParsedDocumentChunk(
            chunk_id="chunk-1",
            document_id="doc-1",
            filename="policy.txt",
            page_number=1,
            text="annual premium is 2000, sum assured is 500000, no guaranteed renewal",
        )
    ]


def test_llm_provider_mock_heuristic_extracts_core_fields():
    out = llm_field_extractor_service.extract(
        provider_name="mock_heuristic",
        chunks=_chunks(),
        classified_documents=_classified(),
    )

    assert out.provider_name == "mock_heuristic"
    assert out.extracted_fields["premium"]["annual_premium"] == 2000
    assert out.extracted_fields["premium"]["sum_assured"] == 500000
    assert out.extracted_fields["renewal"]["is_guaranteed_renewal"] is False


def test_llm_provider_openai_compatible_stub():
    out = llm_field_extractor_service.extract(
        provider_name="openai_compatible",
        chunks=_chunks(),
        classified_documents=_classified(),
    )

    assert out.provider_name == "openai_compatible"
    assert any(
        item in out.warnings
        for item in [
            "openai_compatible_provider_not_configured",
            "openai_compatible_provider_stub_in_use",
        ]
    )


def test_llm_provider_unknown_fallback_to_mock():
    out = llm_field_extractor_service.extract(
        provider_name="nonexistent_provider",
        chunks=_chunks(),
        classified_documents=_classified(),
    )

    # 未知 provider 会回退到 mock，保证系统始终可运行。
    assert out.provider_name == "mock_heuristic"


def test_mock_heuristic_prefers_ci_signals_over_incidental_auto_terms():
    chunks = [
        ParsedDocumentChunk(
            chunk_id="chunk-2",
            document_id="doc-2",
            filename="policy.txt",
            page_number=1,
            text="守护重疾23 两全保险 轻症 中症 免责条款含机动车定义",
        )
    ]
    out = llm_field_extractor_service.extract(
        provider_name="mock_heuristic",
        chunks=chunks,
        classified_documents=_classified(),
    )
    assert out.extracted_fields["product"]["product_type"] == "critical_illness"
