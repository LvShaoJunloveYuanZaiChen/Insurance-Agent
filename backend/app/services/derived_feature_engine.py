from __future__ import annotations

from typing import Any


class DerivedFeatureEngine:
    """Compute derived features used by rule evaluation.

    The engine is intentionally independent from LangGraph node code so we can
    reuse it in API endpoints and future subgraphs.
    """

    DEPOSIT_KEYWORDS = ["deposit", "fixed deposit", "savings substitute", "bank-like", "像存款", "存款替代", "保本保息"]
    GUARANTEED_RETURN_KEYWORDS = [
        "guaranteed return",
        "guaranteed yield",
        "principal guaranteed",
        "收益确定",
        "稳赚",
        "保本保息",
    ]
    ABSOLUTE_PROMISE_KEYWORDS = [
        "all covered",
        "100 percent claim",
        "no condition claim",
        "一定赔",
        "100%赔",
        "包赔",
        "全都赔",
    ]
    FORMULA_REGISTRY = {
        "derived_features.ratio.cash_value_to_paid_year_3": {
            "formula": "cash_value.year_3 / (premium.annual_premium * 3)",
            "inputs": ["normalized_input.cash_value.year_3.value", "normalized_input.premium.annual_premium.value"],
            "explanation": "Shows recovery ratio if policy is surrendered around year 3.",
        },
        "derived_features.ratio.cash_value_to_paid_year_5": {
            "formula": "cash_value.year_5 / (premium.annual_premium * 5)",
            "inputs": ["normalized_input.cash_value.year_5.value", "normalized_input.premium.annual_premium.value"],
            "explanation": "Shows recovery ratio if policy is surrendered around year 5.",
        },
        "derived_features.amount.surrender_loss_year_3": {
            "formula": "(premium.annual_premium * 3) - cash_value.year_3",
            "inputs": ["normalized_input.premium.annual_premium.value", "normalized_input.cash_value.year_3.value"],
            "explanation": "Estimated absolute surrender loss by year 3.",
        },
        "derived_features.amount.surrender_loss_year_5": {
            "formula": "(premium.annual_premium * 5) - cash_value.year_5",
            "inputs": ["normalized_input.premium.annual_premium.value", "normalized_input.cash_value.year_5.value"],
            "explanation": "Estimated absolute surrender loss by year 5.",
        },
        "derived_features.ratio.coverage_period_matches_responsibility": {
            "formula": "product.coverage_end_age / user_profile.responsibility_end_age",
            "inputs": ["normalized_input.product.coverage_end_age.value", "normalized_input.user_profile.responsibility_end_age.value"],
            "explanation": "Checks if policy duration covers responsibility horizon.",
        },
        "derived_features.ratio.occupation_match": {
            "formula": "underwriting.occupation_class == user_profile.occupation_class ? 1 : 0",
            "inputs": ["normalized_input.underwriting.occupation_class.value", "normalized_input.user_profile.occupation_class.value"],
            "explanation": "Occupation mismatch may indicate underwriting inconsistency.",
        },
    }

    def compute(self, normalized_input: dict[str, Any]) -> dict[str, Any]:
        """Compute full derived feature payload.

        Input dependency summary:
        - Cash value ratios/losses: premium.annual_premium, cash_value.year_3/year_5
        - Coverage-responsibility match: product.coverage_end_age, user_profile.responsibility_end_age
        - Occupation match: underwriting.occupation_class, user_profile.occupation_class
        - CI scores: coverage.critical_illness.*
        - Sales pitch phrase flags: sales_evidence.chat_text

        Missing field handling:
        - If required values are missing or invalid, result value is None.
        - Missing paths are appended to `_meta.missing_fields`.
        """

        missing: set[str] = set()

        annual_premium = self._num(normalized_input, "premium.annual_premium.value", missing)
        cash3 = self._num(normalized_input, "cash_value.year_3.value", missing)
        cash5 = self._num(normalized_input, "cash_value.year_5.value", missing)

        paid3 = annual_premium * 3 if annual_premium is not None else None
        paid5 = annual_premium * 5 if annual_premium is not None else None

        ratio_cash_paid_3 = self._safe_div(cash3, paid3)
        ratio_cash_paid_5 = self._safe_div(cash5, paid5)

        surrender_loss_3 = self._safe_sub(paid3, cash3)
        surrender_loss_5 = self._safe_sub(paid5, cash5)

        coverage_end_age = self._num(normalized_input, "product.coverage_end_age.value", missing)
        responsibility_end_age = self._num(normalized_input, "user_profile.responsibility_end_age.value", missing)
        coverage_period_matches = None
        if coverage_end_age is not None and responsibility_end_age is not None and responsibility_end_age > 0:
            coverage_period_matches = min(1.0, coverage_end_age / responsibility_end_age)

        uw_occ = self._text(normalized_input, "underwriting.occupation_class.value", missing)
        user_occ = self._text(normalized_input, "user_profile.occupation_class.value", missing)
        occupation_match = None
        if uw_occ is not None and user_occ is not None:
            occupation_match = 1.0 if uw_occ.strip().lower() == user_occ.strip().lower() else 0.0

        ci_has_mild = self._bool(normalized_input, "coverage.critical_illness.has_mild.value", missing)
        ci_has_moderate = self._bool(normalized_input, "coverage.critical_illness.has_moderate.value", missing)
        ci_mild_ratio = self._num(normalized_input, "coverage.critical_illness.mild_ratio.value", missing)
        ci_moderate_ratio = self._num(normalized_input, "coverage.critical_illness.moderate_ratio.value", missing)
        ci_freq_mild = self._num(
            normalized_input,
            "coverage.critical_illness.high_freq_mild_coverage_score.value",
            missing,
        )
        ci_freq_moderate = self._num(
            normalized_input,
            "coverage.critical_illness.high_freq_moderate_coverage_score.value",
            missing,
        )

        ci_mild_structure = None
        if ci_has_mild is not None and ci_mild_ratio is not None:
            ci_mild_structure = ci_mild_ratio * 100 if ci_has_mild else 0.0

        ci_moderate_structure = None
        if ci_has_moderate is not None and ci_moderate_ratio is not None:
            ci_moderate_structure = ci_moderate_ratio * 100 if ci_has_moderate else 0.0

        ci_high_freq_score = None
        if ci_freq_mild is not None and ci_freq_moderate is not None:
            ci_high_freq_score = (ci_freq_mild + ci_freq_moderate) / 2

        chat_text = self._text(normalized_input, "sales_evidence.chat_text.value", missing) or ""
        chat_lower = chat_text.lower()

        deposit_like_pitch = self._contains_any(chat_lower, self.DEPOSIT_KEYWORDS)
        guaranteed_return_pitch = self._contains_any(chat_lower, self.GUARANTEED_RETURN_KEYWORDS)
        absolute_claim_promise = self._contains_any(chat_lower, self.ABSOLUTE_PROMISE_KEYWORDS)

        return {
            "ratio": {
                "cash_value_to_paid_year_3": ratio_cash_paid_3,
                "cash_value_to_paid_year_5": ratio_cash_paid_5,
                "coverage_period_matches_responsibility": coverage_period_matches,
                "occupation_match": occupation_match,
            },
            "amount": {
                "surrender_loss_year_3": surrender_loss_3,
                "surrender_loss_year_5": surrender_loss_5,
            },
            "score": {
                "ci_mild_structure": ci_mild_structure,
                "ci_moderate_structure": ci_moderate_structure,
                "ci_high_frequency_coverage": ci_high_freq_score,
            },
            "sales_evidence": {
                "risk_phrases": {
                    "deposit_like_pitch": deposit_like_pitch,
                    "guaranteed_return_pitch": guaranteed_return_pitch,
                    "absolute_claim_promise": absolute_claim_promise,
                }
            },
            "_meta": {
                "missing_fields": sorted(missing),
            },
        }

    def explain(self, field_path: str) -> dict[str, Any] | None:
        """Return formula-level explanation for one derived field path."""

        return self.FORMULA_REGISTRY.get(field_path)

    def _safe_div(self, numerator: float | None, denominator: float | None) -> float | None:
        if numerator is None or denominator in (None, 0):
            return None
        return numerator / denominator

    def _safe_sub(self, left: float | None, right: float | None) -> float | None:
        if left is None or right is None:
            return None
        return left - right

    def _contains_any(self, text: str, keywords: list[str]) -> bool:
        return any(word in text for word in keywords)

    def _num(self, data: dict[str, Any], path: str, missing: set[str]) -> float | None:
        value = self._get_path(data, path)
        if value is None:
            missing.add(path)
            return None
        if isinstance(value, (int, float)):
            return float(value)
        return None

    def _bool(self, data: dict[str, Any], path: str, missing: set[str]) -> bool | None:
        value = self._get_path(data, path)
        if value is None:
            missing.add(path)
            return None
        if isinstance(value, bool):
            return value
        return None

    def _text(self, data: dict[str, Any], path: str, missing: set[str]) -> str | None:
        value = self._get_path(data, path)
        if value is None:
            missing.add(path)
            return None
        return str(value)

    def _get_path(self, data: dict[str, Any], path: str):
        current = data
        for part in path.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current


derived_feature_engine = DerivedFeatureEngine()
