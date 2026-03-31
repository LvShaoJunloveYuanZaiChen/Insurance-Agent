from __future__ import annotations

from datetime import datetime, timezone

from app.schemas.common import EvidenceSource, FieldStatus, FieldValue
from app.schemas.document import ClassifiedDocument
from app.schemas.normalized_case import MetaSection, NormalizedCaseInput


class NormalizedInputService:
    """Map raw extraction layer to canonical normalized input schema."""

    def normalize(
        self,
        *,
        case_id: str,
        user_id: str | None,
        classified_documents: list[ClassifiedDocument],
        extracted_fields: dict,
    ) -> NormalizedCaseInput:
        """Build full normalized payload with explicit placeholders for missing fields."""

        normalized = NormalizedCaseInput(
            meta=MetaSection(case_id=case_id, user_id=user_id, normalized_at=datetime.now(timezone.utc)),
            documents=classified_documents,
        )

        primary_doc = self._primary_doc(classified_documents)
        source = self._source(primary_doc)

        # Product
        normalized.product.name = self._fv(extracted_fields.get("product", {}).get("name"), source=source)
        normalized.product.product_type = self._fv(extracted_fields.get("product", {}).get("product_type"), source=source)
        normalized.product.coverage_end_age = self._fv(
            extracted_fields.get("product", {}).get("coverage_end_age"),
            unit="age",
            source=source,
        )

        # Premium and amount-like fields
        normalized.premium.annual_premium = self._fv(
            extracted_fields.get("premium", {}).get("annual_premium"),
            unit="CNY/year",
            source=source,
        )
        normalized.premium.sum_assured = self._fv(
            extracted_fields.get("premium", {}).get("sum_assured"),
            unit="CNY",
            source=source,
        )

        # Coverage
        coverage = extracted_fields.get("coverage", {})
        normalized.coverage.general.waiting_period_days = self._fv(
            coverage.get("general", {}).get("waiting_period_days"),
            unit="day",
            source=source,
        )
        normalized.coverage.medical.has_external_drug = self._fv(
            coverage.get("medical", {}).get("has_external_drug"),
            source=source,
        )
        normalized.coverage.medical.has_outpatient_special_drug = self._fv(
            coverage.get("medical", {}).get("has_outpatient_special_drug"),
            source=source,
        )
        normalized.coverage.critical_illness.has_mild = self._fv(
            coverage.get("critical_illness", {}).get("has_mild"),
            source=source,
        )
        normalized.coverage.critical_illness.has_moderate = self._fv(
            coverage.get("critical_illness", {}).get("has_moderate"),
            source=source,
        )
        normalized.coverage.critical_illness.mild_ratio = self._fv(
            coverage.get("critical_illness", {}).get("mild_ratio"),
            unit="ratio",
            source=source,
        )
        normalized.coverage.critical_illness.moderate_ratio = self._fv(
            coverage.get("critical_illness", {}).get("moderate_ratio"),
            unit="ratio",
            source=source,
        )
        normalized.coverage.critical_illness.high_freq_mild_coverage_score = self._fv(
            coverage.get("critical_illness", {}).get("high_freq_mild_coverage_score"),
            unit="score",
            source=source,
        )
        normalized.coverage.critical_illness.high_freq_moderate_coverage_score = self._fv(
            coverage.get("critical_illness", {}).get("high_freq_moderate_coverage_score"),
            unit="score",
            source=source,
        )

        # Renewal
        renewal = extracted_fields.get("renewal", {})
        normalized.renewal.is_guaranteed_renewal = self._fv(renewal.get("is_guaranteed_renewal"), source=source)
        normalized.renewal.requires_underwriting = self._fv(renewal.get("requires_underwriting"), source=source)

        # Cash value
        normalized.cash_value.year_3 = self._fv(
            extracted_fields.get("cash_value", {}).get("year_3"),
            unit="CNY",
            source=source,
        )
        normalized.cash_value.year_5 = self._fv(
            extracted_fields.get("cash_value", {}).get("year_5"),
            unit="CNY",
            source=source,
        )

        # Benefit
        benefit = extracted_fields.get("benefit", {})
        normalized.benefit.guaranteed_amount = self._fv(benefit.get("guaranteed_amount"), unit="CNY", source=source)
        normalized.benefit.non_guaranteed_amount = self._fv(
            benefit.get("non_guaranteed_amount"),
            unit="CNY",
            source=source,
        )

        # Disclosure / underwriting / user profile
        disclosure = extracted_fields.get("disclosure", {})
        normalized.disclosure.health_questions = self._fv(disclosure.get("health_questions"), source=source)

        exclusions = extracted_fields.get("exclusions", {})
        normalized.exclusions.key_exclusions = self._fv(exclusions.get("key_exclusions"), source=source)

        underwriting = extracted_fields.get("underwriting", {})
        normalized.underwriting.occupation_class = self._fv(underwriting.get("occupation_class"), source=source)

        user_profile = extracted_fields.get("user_profile", {})
        normalized.user_profile.annual_income = self._fv(user_profile.get("annual_income"), unit="CNY/year", source=source)
        normalized.user_profile.health_flags = self._fv(user_profile.get("health_flags"), source=source)
        normalized.user_profile.responsibility_end_age = self._fv(
            user_profile.get("responsibility_end_age"),
            unit="age",
            source=source,
        )
        normalized.user_profile.occupation_class = self._fv(user_profile.get("occupation_class"), source=source)

        # Sales evidence
        sales_source = self._source(self._chat_doc(classified_documents))
        normalized.sales_evidence.chat_text = self._fv(
            extracted_fields.get("sales_evidence", {}).get("chat_text"),
            source=sales_source,
        )

        # Illustration / auto
        normalized.illustration.projected_irr = self._fv(
            extracted_fields.get("illustration", {}).get("projected_irr"),
            unit="ratio",
            source=source,
            confidence=0.62,
        )

        auto = extracted_fields.get("auto", {})
        normalized.auto.vehicle_model = self._fv(auto.get("vehicle_model"), source=source)
        normalized.auto.commercial_third_party_limit = self._fv(
            auto.get("commercial_third_party_limit"),
            unit="CNY",
            source=source,
        )
        normalized.auto.third_party_liability.is_insured = self._fv(
            auto.get("third_party_liability", {}).get("is_insured"),
            source=source,
        )
        normalized.auto.third_party_liability.limit = self._fv(
            auto.get("third_party_liability", {}).get("limit"),
            unit="CNY",
            source=source,
        )
        normalized.auto.out_of_medicare_drug_cover.is_insured = self._fv(
            auto.get("out_of_medicare_drug_cover", {}).get("is_insured"),
            source=source,
        )

        # Legacy ratio and completeness placeholders kept for compatibility.
        annual_income = normalized.user_profile.annual_income.value
        annual_premium = normalized.premium.annual_premium.value
        ratio = None
        if isinstance(annual_income, (int, float)) and annual_income:
            ratio = annual_premium / annual_income if isinstance(annual_premium, (int, float)) else None
        normalized.ratio.premium_to_income_ratio = self._fv(ratio, unit="ratio", source=source, confidence=0.5)

        missing_items = extracted_fields.get("material_completeness", {}).get("missing_items", [])
        score = max(0.0, 1.0 - (0.1 * len(missing_items)))
        normalized.material_completeness.missing_items = self._fv(missing_items, source=source, confidence=0.7)
        normalized.material_completeness.score = self._fv(score, unit="ratio", source=source, confidence=0.7)

        return normalized

    def _fv(
        self,
        value,
        *,
        unit: str | None = None,
        source: list[EvidenceSource] | None = None,
        confidence: float = 0.75,
    ) -> FieldValue:
        """Create FieldValue with consistent status mapping."""

        has_value = value is not None and value != ""
        return FieldValue(
            value=value,
            display_value=None if value is None else str(value),
            unit=unit,
            source=source or [],
            confidence=confidence if has_value else 0.0,
            status=FieldStatus.extracted if has_value else FieldStatus.missing,
        )

    def _primary_doc(self, docs: list[ClassifiedDocument]) -> ClassifiedDocument | None:
        for doc in docs:
            if doc.is_primary:
                return doc
        return docs[0] if docs else None

    def _chat_doc(self, docs: list[ClassifiedDocument]) -> ClassifiedDocument | None:
        for doc in docs:
            if doc.doc_type.value == "chat_record":
                return doc
        return None

    def _source(self, doc: ClassifiedDocument | None) -> list[EvidenceSource]:
        if doc is None:
            return []
        return [
            EvidenceSource(
                document_id=doc.document_id,
                filename=doc.filename,
                page=1,
                quote=doc.text_preview,
                source_kind=doc.source_kind.value,
            )
        ]


normalized_input_service = NormalizedInputService()
