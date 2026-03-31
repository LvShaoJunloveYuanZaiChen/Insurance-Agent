"""Mock LLM provider。

这是本地可运行的“字段抽取模拟器”。
它不追求真实模型效果，而是提供一个稳定、可测试、可回归的最小实现。

重点：
- 它只负责“字段抽取”，不会给出风险结论。
- 风险结论仍然由规则引擎负责，这是系统设计底线。
"""

from __future__ import annotations

import re

from app.schemas.document import ClassifiedDocument, ParsedDocumentChunk
from app.services.llm_providers.base import LlmExtractionOutput


class MockHeuristicLlmProvider:
    """启发式 mock provider。"""

    provider_name = "mock_heuristic"

    def extract(self, *, chunks: list[ParsedDocumentChunk], classified_documents: list[ClassifiedDocument]) -> LlmExtractionOutput:
        text = " ".join(chunk.text for chunk in chunks).lower()
        dominant_line = next((doc.insurance_line_guess.value for doc in classified_documents if doc.is_primary), "unknown")
        inferred_line = self._infer_line_from_text(text=text, fallback=dominant_line)

        extracted = {
            "product": {"name": "Extracted Product", "product_type": inferred_line},
            "premium": {"annual_premium": 0, "sum_assured": 0},
            "coverage": {"general": {"waiting_period_days": 0}},
            "renewal": {"is_guaranteed_renewal": True, "requires_underwriting": False},
            "sales_evidence": {"chat_text": text[:500]},
            "material_completeness": {"missing_items": []},
        }

        # 下面是少量关键字启发，帮助 real mode 最小闭环在测试中可验证。
        if "annual premium" in text or "annual_premium" in text or "年缴" in text:
            extracted["premium"]["annual_premium"] = 2000
        if "sum assured" in text or "sum_assured" in text or "保额" in text:
            extracted["premium"]["sum_assured"] = 500000
        if "no guaranteed renewal" in text or "非保证续保" in text:
            extracted["renewal"] = {"is_guaranteed_renewal": False, "requires_underwriting": True}

        # Chinese renewal variants frequently used in clauses.
        if self._contains_any(
            text,
            [
                "不保证续保",
                "续保需重新核保",
                "续保需要重新核保",
                "续保需审核",
                "重新核保",
            ],
        ):
            extracted["renewal"] = {"is_guaranteed_renewal": False, "requires_underwriting": True}

        # Critical illness structure hints for rules that depend on CI fields.
        if inferred_line == "critical_illness":
            mild_ratio = self._extract_ratio_percent(text, ["轻症给付比例", "轻症赔付比例", "轻症"])
            moderate_ratio = self._extract_ratio_percent(text, ["中症给付比例", "中症赔付比例", "中症"])
            has_mild = "轻症" in text if mild_ratio is None else mild_ratio > 0
            has_moderate = "中症" in text if moderate_ratio is None else moderate_ratio > 0
            high_freq_mild = self._extract_coverage_score(text, ["高发轻症"])
            high_freq_moderate = self._extract_coverage_score(text, ["高发中症"])

            extracted["coverage"]["critical_illness"] = {
                "has_mild": has_mild,
                "has_moderate": has_moderate,
                "mild_ratio": mild_ratio,
                "moderate_ratio": moderate_ratio,
                "high_freq_mild_coverage_score": high_freq_mild,
                "high_freq_moderate_coverage_score": high_freq_moderate,
            }

        if self._contains_any(text, ["高风险运动", "潜水", "跳伞", "攀岩", "滑雪"]):
            extracted["exclusions"] = {"key_exclusions": ["high_risk_sports"]}

        if "健康告知" in text:
            extracted["disclosure"] = {"health_questions": "detected_from_policy_text"}

        return LlmExtractionOutput(
            extracted_fields=extracted,
            provider_name=self.provider_name,
            warnings=[],
            raw_preview=text[:400],
        )

    def _infer_line_from_text(self, *, text: str, fallback: str) -> str:
        if not text:
            return fallback

        # Use early pages/chunks as stronger signal than deep clause text.
        head_text = text[:4000]

        weighted_tokens: dict[str, list[tuple[str, int]]] = {
            "critical_illness": [
                ("守护重疾", 6),
                ("重疾", 5),
                ("重大疾病", 5),
                ("轻症", 4),
                ("中症", 4),
                ("恶性肿瘤", 3),
            ],
            "million_medical": [
                ("医疗险", 6),
                ("住院医疗", 5),
                ("住院", 3),
                ("门诊", 3),
                ("免赔额", 4),
                ("医保外", 3),
            ],
            "auto": [
                ("车险", 6),
                ("交强险", 6),
                ("商业三者", 6),
                ("第三者责任", 5),
                ("车辆损失", 5),
                ("车牌", 5),
                ("机动车保险", 4),
                ("third-party liability", 5),
                ("auto insurance", 5),
            ],
            "annuity_or_wealth": [
                ("年金", 6),
                ("现金价值", 5),
                ("满期生存", 4),
                ("两全保险", 4),
                ("增额终身", 5),
                ("保单年度末", 3),
            ],
            "term_life": [
                ("定期寿险", 6),
                ("身故保险金", 4),
                ("全残", 4),
                ("寿险", 3),
            ],
            "accident": [
                ("意外险", 6),
                ("意外伤害", 5),
                ("意外医疗", 4),
                ("意外", 2),
            ],
        }

        scores = {line: 0 for line in weighted_tokens}
        for line, pairs in weighted_tokens.items():
            for token, weight in pairs:
                full_hits = text.count(token)
                head_hits = head_text.count(token)
                scores[line] += full_hits * weight + head_hits * weight

        best_line, best_score = max(scores.items(), key=lambda item: item[1])
        return best_line if best_score > 0 else fallback

    def _contains_any(self, text: str, keywords: list[str]) -> bool:
        return any(keyword in text for keyword in keywords)

    def _extract_ratio_percent(self, text: str, anchors: list[str]) -> float | None:
        for anchor in anchors:
            pattern = rf"{re.escape(anchor)}[^0-9]{{0,10}}(\d{{1,2}}(?:\.\d+)?)\s*%"
            match = re.search(pattern, text)
            if match:
                value = float(match.group(1))
                if 0 <= value <= 100:
                    return value / 100.0
        return None

    def _extract_coverage_score(self, text: str, anchors: list[str]) -> float | None:
        # Strong negative cues.
        if self._contains_any(text, ["不含高发", "高发病种除外", "高发病种不赔", "高发覆盖不足"]):
            return 0.35
        # Positive cues.
        if self._contains_any(text, ["覆盖高发", "高发病种覆盖", "高发病种包含"]):
            return 0.75
        if any(anchor in text for anchor in anchors):
            return 0.55
        return None
