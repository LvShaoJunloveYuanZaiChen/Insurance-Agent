from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.schemas.case import CaseCreateRequest


@dataclass(slots=True)
class DemoCaseMeta:
    """Metadata for one built-in demo case fixture."""

    case_key: str
    title: str
    insurance_line: str
    description: str
    fixture_file: str
    expected_rule_ids: list[str]


class DemoCaseService:
    """Load and expose built-in demo fixtures for stable MVP walkthrough.

    TODO(stage-7): Move demo catalog to YAML/DB once PM and QA maintain separate packs.
    """

    def __init__(self, fixtures_root: Path) -> None:
        self.fixtures_root = fixtures_root
        self._catalog = self._build_catalog()

    def list_cases(self) -> list[DemoCaseMeta]:
        """Return ordered demo case catalog for frontend selector."""

        return list(self._catalog.values())

    def load_case_payload(self, case_key: str) -> CaseCreateRequest:
        """Load one fixture file and parse as standard CaseCreateRequest."""

        meta = self._catalog.get(case_key)
        if meta is None:
            raise KeyError(f"demo case not found: {case_key}")
        fixture_path = self.fixtures_root / meta.fixture_file
        payload = json.loads(fixture_path.read_text(encoding="utf-8-sig"))
        return CaseCreateRequest.model_validate(payload)

    def _build_catalog(self) -> dict[str, DemoCaseMeta]:
        """Static MVP demo catalog.

        Keeping this mapping centralized avoids hardcoding fixture names inside API routes.
        """

        return {
            "million_medical": DemoCaseMeta(
                case_key="million_medical",
                title="百万医疗险样本",
                insurance_line="million_medical",
                description="演示非保证续保、外购药/特药责任缺失与误导话术风险。",
                fixture_file="million_medical_case.json",
                expected_rule_ids=[
                    "R0_RENEWAL_NOT_GUARANTEED",
                    "R0_MEDICAL_EXTERNAL_DRUG_MISSING",
                    "R0_SALES_WEAKEN_EXCLUSION",
                ],
            ),
            "critical_illness": DemoCaseMeta(
                case_key="critical_illness",
                title="重疾险样本",
                insurance_line="critical_illness",
                description="演示轻中症责任偏弱、高发轻中症覆盖不足、职业分类不匹配。",
                fixture_file="critical_illness_case.json",
                expected_rule_ids=[
                    "R0_CI_MILD_MODERATE_WEAK",
                    "R0_CI_HIGH_FREQ_COVERAGE_WEAK",
                    "R0_OCCUPATION_MISMATCH",
                ],
            ),
            "accident": DemoCaseMeta(
                case_key="accident",
                title="意外险样本",
                insurance_line="accident",
                description="演示高风险活动免责与免责弱化话术风险。",
                fixture_file="accident_case.json",
                expected_rule_ids=[
                    "R0_HIGH_RISK_ACTIVITY_EXCLUSION",
                    "R0_SALES_WEAKEN_EXCLUSION",
                ],
            ),
            "term_life": DemoCaseMeta(
                case_key="term_life",
                title="定期寿险样本",
                insurance_line="term_life",
                description="演示保障期限不匹配、健康告知风险与销售弱化告知话术。",
                fixture_file="term_life_case.json",
                expected_rule_ids=[
                    "R0_TERM_LIFE_PERIOD_MISMATCH",
                    "R0_HEALTH_DISCLOSURE_HIGH_RISK",
                    "R0_DISCLOSURE_WEAKENED_BY_SALES",
                ],
            ),
            "wealth": DemoCaseMeta(
                case_key="wealth",
                title="理财险+销售聊天样本",
                insurance_line="annuity_or_wealth",
                description="演示前5年退保损失、收益演示误导、存款化销售话术。",
                fixture_file="wealth_case.json",
                expected_rule_ids=[
                    "R0_SURRENDER_LOSS_HIGH_5Y",
                    "R0_ILLUSTRATION_NOT_GUARANTEED",
                    "R0_WEALTH_DEPOSIT_PITCH",
                ],
            ),
            "auto": DemoCaseMeta(
                case_key="auto",
                title="车险样本",
                insurance_line="auto",
                description="演示三者险保额不足、医保外用药缺失、全险误导话术。",
                fixture_file="auto_case.json",
                expected_rule_ids=[
                    "R0_AUTO_TPL_LOW_LIMIT",
                    "R0_AUTO_OUT_OF_MEDICARE_MISSING",
                    "R0_AUTO_ALL_RISK_MISLEADING",
                ],
            ),
        }

    def to_dict(self, meta: DemoCaseMeta) -> dict[str, Any]:
        """Serialize demo meta for API responses."""

        return {
            "case_key": meta.case_key,
            "title": meta.title,
            "insurance_line": meta.insurance_line,
            "description": meta.description,
            "fixture_file": meta.fixture_file,
            "expected_rule_ids": meta.expected_rule_ids,
        }


demo_case_service = DemoCaseService(fixtures_root=Path(__file__).resolve().parents[3] / "fixtures" / "mock_cases")
