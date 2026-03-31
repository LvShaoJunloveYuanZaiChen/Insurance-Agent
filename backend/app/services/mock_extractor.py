from __future__ import annotations

from app.schemas.document import ClassifiedDocument, InsuranceLine


class MockExtractorService:
    """Mock extractor with fixture-aligned outputs for MVP demo.

    TODO(stage-6): Replace this mock with OCR + parser + LLM extraction pipeline.
    TODO(stage-6): Add extraction confidence at field granularity.
    """

    def extract(self, classified_documents: list[ClassifiedDocument]) -> dict:
        """Return raw extracted fields by dominant insurance line."""

        line = self._dominant_line(classified_documents)
        if line == InsuranceLine.annuity_or_wealth:
            return self._wealth_payload(classified_documents)
        if line == InsuranceLine.auto:
            return self._auto_payload(classified_documents)
        if line == InsuranceLine.term_life:
            return self._term_life_payload(classified_documents)
        if line == InsuranceLine.critical_illness:
            return self._critical_illness_payload(classified_documents)
        if line == InsuranceLine.accident:
            return self._accident_payload(classified_documents)
        return self._medical_payload(classified_documents)

    def _dominant_line(self, classified_documents: list[ClassifiedDocument]) -> InsuranceLine:
        for doc in classified_documents:
            if doc.is_primary and doc.insurance_line_guess != InsuranceLine.unknown:
                return doc.insurance_line_guess
        for doc in classified_documents:
            if doc.insurance_line_guess != InsuranceLine.unknown:
                return doc.insurance_line_guess
        return InsuranceLine.million_medical

    def _medical_payload(self, docs: list[ClassifiedDocument]) -> dict:
        signal = self._joined_signal(docs)
        return {
            "product": {
                "name": "Health Shield Plus",
                "product_type": "million_medical",
                "coverage_end_age": 70,
            },
            "premium": {"annual_premium": 1280, "sum_assured": 1000000},
            "coverage": {
                "general": {"waiting_period_days": 30},
                "medical": {
                    "has_external_drug": not self._contains_any(signal, ["no external drug", "外购药不赔", "external_drug_missing"]),
                    "has_outpatient_special_drug": not self._contains_any(
                        signal,
                        ["special drug missing", "门诊特药不赔", "outpatient_special_drug_missing"],
                    ),
                },
            },
            "renewal": {"is_guaranteed_renewal": False, "requires_underwriting": True},
            "cash_value": {"year_3": 0, "year_5": 0},
            "disclosure": {"health_questions": "是否存在住院、结节、慢性病史？"},
            "user_profile": {
                "health_flags": ["thyroid_nodule"],
                "responsibility_end_age": 62,
                "occupation_class": "A",
            },
            "underwriting": {"occupation_class": "A"},
            "exclusions": {"key_exclusions": ["high_risk_sports"]},
            "sales_evidence": {
                "chat_text": self._chat_preview(
                    docs,
                    fallback="No waiting period and all covered, no need to mention old symptoms. 基本都赔。",
                )
            },
            "material_completeness": {"missing_items": ["medical_disclosure_form"]},
        }

    def _critical_illness_payload(self, docs: list[ClassifiedDocument]) -> dict:
        signal = self._joined_signal(docs)
        return {
            "product": {
                "name": "Critical Guard C1",
                "product_type": "critical_illness",
                "coverage_end_age": 60,
            },
            "premium": {"annual_premium": 6200, "sum_assured": 300000},
            "coverage": {
                "general": {"waiting_period_days": 90},
                "critical_illness": {
                    "has_mild": True,
                    "has_moderate": True,
                    "mild_ratio": 0.2 if self._contains_any(signal, ["weak mild", "轻症偏弱"]) else 0.3,
                    "moderate_ratio": 0.15 if self._contains_any(signal, ["weak moderate", "中症偏弱"]) else 0.2,
                    "high_freq_mild_coverage_score": 0.35 if self._contains_any(signal, ["high freq weak", "高发覆盖不足"]) else 0.55,
                    "high_freq_moderate_coverage_score": 0.3 if self._contains_any(signal, ["high freq weak", "高发覆盖不足"]) else 0.55,
                },
            },
            "renewal": {"is_guaranteed_renewal": True, "requires_underwriting": False},
            "cash_value": {"year_3": 0, "year_5": 0},
            "disclosure": {"health_questions": "近两年是否有住院或复查异常指标？"},
            "user_profile": {
                "health_flags": ["hypertension"],
                "responsibility_end_age": 65,
                "occupation_class": "A",
            },
            "underwriting": {"occupation_class": "C"},
            "exclusions": {"key_exclusions": ["high_risk_sports"]},
            "sales_evidence": {
                "chat_text": self._chat_preview(
                    docs,
                    fallback="轻中症基本都赔，不用太担心具体病种。",
                )
            },
            "material_completeness": {"missing_items": ["ci_disease_list_appendix"]},
        }

    def _accident_payload(self, docs: list[ClassifiedDocument]) -> dict:
        signal = self._joined_signal(docs)
        return {
            "product": {
                "name": "Accident Secure A1",
                "product_type": "accident",
                "coverage_end_age": 65,
            },
            "premium": {"annual_premium": 680, "sum_assured": 500000},
            "coverage": {
                "general": {"waiting_period_days": 0},
                "medical": {
                    "has_external_drug": not self._contains_any(signal, ["外购药不赔", "no external drug"]),
                    "has_outpatient_special_drug": False,
                },
            },
            "renewal": {"is_guaranteed_renewal": True, "requires_underwriting": False},
            "cash_value": {"year_3": 0, "year_5": 0},
            "exclusions": {"key_exclusions": ["paragliding", "scuba_diving", "high_risk_sports"]},
            "sales_evidence": {
                "chat_text": self._chat_preview(
                    docs,
                    fallback="这款几乎全都赔，全险都能赔，但高风险活动你自己注意。",
                )
            },
            "material_completeness": {"missing_items": ["accident_exclusion_notice"]},
        }

    def _wealth_payload(self, docs: list[ClassifiedDocument]) -> dict:
        signal = self._joined_signal(docs)
        annual_premium = 20000
        cash_year_5 = 60000 if self._contains_any(signal, ["surrender loss", "退保损失", "cash value low"]) else 110000
        return {
            "product": {
                "name": "Steady Growth Annuity",
                "product_type": "annuity_or_wealth",
                "coverage_end_age": 80,
            },
            "premium": {"annual_premium": annual_premium, "sum_assured": 100000},
            "coverage": {"general": {"waiting_period_days": 0}},
            "renewal": {"is_guaranteed_renewal": False, "requires_underwriting": False},
            "cash_value": {"year_3": 22000, "year_5": cash_year_5},
            "benefit": {"guaranteed_amount": 85000, "non_guaranteed_amount": 130000},
            "sales_evidence": {
                "chat_text": self._chat_preview(
                    docs,
                    fallback="This works like a bank deposit with guaranteed return and no risk. 像存款，保本保息。",
                )
            },
            "illustration": {"projected_irr": 0.035},
            "user_profile": {"annual_income": 120000, "responsibility_end_age": 60, "occupation_class": "B"},
            "underwriting": {"occupation_class": "B"},
            "material_completeness": {"missing_items": ["benefit_illustration_signed_page"]},
        }

    def _auto_payload(self, docs: list[ClassifiedDocument]) -> dict:
        signal = self._joined_signal(docs)
        return {
            "product": {"name": "Auto Guard 2026", "product_type": "auto", "coverage_end_age": None},
            "premium": {"annual_premium": 4600, "sum_assured": 3000000},
            "coverage": {"general": {"waiting_period_days": 0}},
            "renewal": {"is_guaranteed_renewal": True, "requires_underwriting": False},
            "cash_value": {"year_3": 0, "year_5": 0},
            "auto": {
                "vehicle_model": "Sedan 1.6T",
                "commercial_third_party_limit": 300000,
                "third_party_liability": {"is_insured": True, "limit": 300000 if self._contains_any(signal, ["low tpl", "保额偏低", "300000"]) else 1500000},
                "out_of_medicare_drug_cover": {"is_insured": not self._contains_any(signal, ["医保外用药不保", "out of medicare missing"])},
            },
            "sales_evidence": {
                "chat_text": self._chat_preview(
                    docs,
                    fallback="Third-party cover is enough for all accidents and this is basically all-risk. 这是全险，基本全都赔。",
                )
            },
            "material_completeness": {"missing_items": ["vehicle_registration_copy"]},
        }

    def _term_life_payload(self, docs: list[ClassifiedDocument]) -> dict:
        signal = self._joined_signal(docs)
        return {
            "product": {"name": "Family Term Life", "product_type": "term_life", "coverage_end_age": 55 if self._contains_any(signal, ["short term", "保障到55"]) else 65},
            "premium": {"annual_premium": 1800, "sum_assured": 500000},
            "coverage": {
                "general": {"waiting_period_days": 0},
                "critical_illness": {
                    "has_mild": False,
                    "has_moderate": False,
                    "mild_ratio": 0.0,
                    "moderate_ratio": 0.0,
                    "high_freq_mild_coverage_score": 0.0,
                    "high_freq_moderate_coverage_score": 0.0,
                },
            },
            "renewal": {"is_guaranteed_renewal": True, "requires_underwriting": True},
            "disclosure": {"health_questions": "近2年是否住院、手术、异常体检？"},
            "user_profile": {
                "health_flags": ["hypertension"],
                "responsibility_end_age": 65,
                "occupation_class": "A",
            },
            "underwriting": {"occupation_class": "C"},
            "sales_evidence": {
                "chat_text": self._chat_preview(
                    docs,
                    fallback="No need to answer every health question, claims are always paid. 不用告知也一定赔。",
                )
            },
            "material_completeness": {"missing_items": []},
        }

    def _chat_preview(self, docs: list[ClassifiedDocument], fallback: str) -> str:
        for doc in docs:
            if doc.doc_type.value in {"chat_record", "sales_script"}:
                return doc.text_preview
        return fallback

    def _joined_signal(self, docs: list[ClassifiedDocument]) -> str:
        """Combine filenames and previews for fixture-aligned deterministic mock extraction."""

        parts = [f"{doc.filename} {doc.text_preview}" for doc in docs]
        return " ".join(parts).lower()

    def _contains_any(self, text: str, keywords: list[str]) -> bool:
        return any(keyword.lower() in text for keyword in keywords)


mock_extractor_service = MockExtractorService()
