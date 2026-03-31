from app.core.settings import get_settings
from app.schemas.rule import RuleResult
from app.services.report_aggregation_service import ReportAggregationService


def _sample_hit(rule_id: str, severity: str, confidence: float, category: str, advice_ids: list[str]):
    return RuleResult.model_validate(
        {
            "rule_id": rule_id,
            "rule_name": rule_id,
            "rule_version": "0.1.0",
            "status": "hit",
            "severity": severity,
            "confidence": confidence,
            "category": category,
            "title": rule_id,
            "summary": "summary",
            "rationale": "rationale",
            "evidence": [],
            "advice_ids": advice_ids,
            "report_slots": ["slot"],
            "missing_fields": [],
        }
    )


def test_report_aggregation_and_top_3_sorting():
    service = ReportAggregationService(config_root=get_settings().config_root)
    input_summary = {
        "document_count": 2,
        "document_types": ["policy_contract"],
        "material_completeness_score": 0.8,
        "material_flags": [],
        "detected_product_types": ["annuity_or_wealth"],
    }

    rules = [
        _sample_hit("R1", "high", 0.60, "wealth", ["advice_check_cash_value_table"]),
        _sample_hit("R2", "high", 0.95, "sales_misleading", ["advice_compare_guaranteed_vs_nonguaranteed"]),
        _sample_hit("R3", "medium", 0.99, "suitability", ["advice_extend_term_life_period"]),
        _sample_hit("R4", "low", 0.99, "material", []),
    ]

    aggregations = service.build_aggregations(rule_results=rules, input_summary=input_summary)

    top = aggregations["top_risks"]
    # High severity first; for same severity, higher confidence first.
    assert top[0]["rule_id"] == "R2"
    assert top[1]["rule_id"] == "R1"
    assert top[2]["rule_id"] == "R3"


def test_recommended_actions_dedup_and_trace():
    service = ReportAggregationService(config_root=get_settings().config_root)
    input_summary = {
        "document_count": 1,
        "document_types": ["policy_contract"],
        "material_completeness_score": 1.0,
        "material_flags": [],
        "detected_product_types": ["auto"],
    }

    rules = [
        _sample_hit("R1", "high", 0.9, "auto", ["advice_raise_tpl_limit"]),
        _sample_hit("R2", "high", 0.8, "auto", ["advice_raise_tpl_limit"]),
    ]

    actions = service.build_aggregations(rule_results=rules, input_summary=input_summary)["recommended_actions"]
    assert len(actions) == 1
    assert actions[0]["advice_id"] == "advice_raise_tpl_limit"
    assert sorted(actions[0]["source_rule_ids"]) == ["R1", "R2"]
