from __future__ import annotations

from app.schemas.document import (
    ClassifiedDocument,
    DocumentCatalogItem,
    DocumentType,
    InsuranceLine,
)


class DocumentClassifierService:
    """Heuristic classifier service for phase-2 preparation.

    Classification logic is isolated from LangGraph nodes so stage-2 can swap in
    model-based classification without touching workflow orchestration.
    """

    def classify_documents(self, catalog: list[DocumentCatalogItem]) -> list[ClassifiedDocument]:
        """Classify each document and mark a single primary policy document."""

        classified: list[ClassifiedDocument] = []
        for item in catalog:
            doc_type, line_guess, confidence = self._classify_one(item)
            classified.append(
                ClassifiedDocument(
                    document_id=item.document_id,
                    filename=item.filename,
                    mime_type=item.mime_type,
                    text_preview=item.text_preview,
                    doc_type=doc_type,
                    insurance_line_guess=line_guess,
                    confidence=confidence,
                    is_primary=False,
                    source_kind=item.source_kind,
                )
            )

        # Mark one primary policy-like document for downstream extraction anchoring.
        primary_marked = False
        for doc in classified:
            if not primary_marked and doc.doc_type in {
                DocumentType.policy_contract,
                DocumentType.proposal_form,
                DocumentType.product_brochure,
            }:
                doc.is_primary = True
                primary_marked = True

        if classified and not primary_marked:
            classified[0].is_primary = True

        return classified

    def _classify_one(self, item: DocumentCatalogItem) -> tuple[DocumentType, InsuranceLine, float]:
        """Classify one document by filename/text heuristics.

        TODO(stage-3): replace with trained classifier + confidence calibration.
        """

        signal = f"{item.filename} {item.text_preview}".lower()

        if "chat" in signal or "wechat" in signal or "sales" in signal or "聊天" in signal or "话术" in signal:
            return DocumentType.chat_record, InsuranceLine.unknown, 0.82
        if "proposal" in signal or "投保单" in signal:
            return DocumentType.proposal_form, self._line_guess(signal), 0.76
        if "brochure" in signal or "benefit" in signal or "条款摘要" in signal or "利益演示" in signal:
            return DocumentType.product_brochure, self._line_guess(signal), 0.74
        if "premium" in signal or "receipt" in signal or "保费" in signal:
            return DocumentType.premium_notice, self._line_guess(signal), 0.72
        if "policy" in signal or "contract" in signal or "保单" in signal or "合同" in signal:
            return DocumentType.policy_contract, self._line_guess(signal), 0.80

        # Fallback with lower confidence.
        return DocumentType.unknown, self._line_guess(signal), 0.55

    def _line_guess(self, signal: str) -> InsuranceLine:
        """Infer insurance line from weak textual signals."""

        if "medical" in signal or "hospital" in signal or "医疗" in signal:
            return InsuranceLine.million_medical
        if "critical" in signal or "cancer" in signal or "重疾" in signal:
            return InsuranceLine.critical_illness
        if "accident" in signal or "意外" in signal:
            return InsuranceLine.accident
        if "term life" in signal or "life" in signal or "定寿" in signal:
            return InsuranceLine.term_life
        if "annuity" in signal or "wealth" in signal or "cash value" in signal or "年金" in signal or "增额终身寿" in signal:
            return InsuranceLine.annuity_or_wealth
        if "auto" in signal or "vehicle" in signal or "car" in signal or "车险" in signal:
            return InsuranceLine.auto
        return InsuranceLine.unknown


classifier_service = DocumentClassifierService()
