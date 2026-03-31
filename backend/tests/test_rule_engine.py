import json
from pathlib import Path

from app.schemas.document import ClassifiedDocument, InputDocument
from app.services.derived_feature_engine import derived_feature_engine
from app.services.document_classifier import classifier_service
from app.services.document_intake import build_document_catalog
from app.services.mock_extractor import mock_extractor_service
from app.services.normalizer import normalized_input_service
from app.services.rule_engine import rule_engine_service


def _load_fixture(name: str) -> dict:
    fixture = Path(__file__).resolve().parents[2] / "fixtures" / "mock_cases" / name
    return json.loads(fixture.read_text(encoding="utf-8-sig"))


def _prepare_case(name: str) -> tuple[dict, dict, list[dict]]:
    payload = _load_fixture(name)
    docs = [InputDocument.model_validate(item) for item in payload["documents"]]
    catalog = build_document_catalog(docs)
    classified = classifier_service.classify_documents(catalog)
    extracted = mock_extractor_service.extract(classified)
    normalized = normalized_input_service.normalize(
        case_id=payload["case_id"],
        user_id=payload.get("user_id"),
        classified_documents=[ClassifiedDocument.model_validate(d.model_dump()) for d in classified],
        extracted_fields=extracted,
    ).model_dump(mode="json")
    derived = derived_feature_engine.compute(normalized)
    results = rule_engine_service.run(normalized_input=normalized, derived_features=derived)
    return normalized, derived, results


def _hit_ids(results: list[dict]) -> set[str]:
    return {r["rule_id"] for r in results if r["status"] == "hit"}


def test_rule_engine_hits_wealth_and_auto_rules():
    _, _, wealth_results = _prepare_case("wealth_case.json")
    wealth_hits = _hit_ids(wealth_results)
    assert "R0_SURRENDER_LOSS_HIGH_5Y" in wealth_hits
    assert "R0_WEALTH_DEPOSIT_PITCH" in wealth_hits
    assert "R0_ILLUSTRATION_NOT_GUARANTEED" in wealth_hits

    _, _, auto_results = _prepare_case("auto_case.json")
    auto_hits = _hit_ids(auto_results)
    assert "R0_AUTO_TPL_LOW_LIMIT" in auto_hits
    assert "R0_AUTO_OUT_OF_MEDICARE_MISSING" in auto_hits
    assert "R0_AUTO_ALL_RISK_MISLEADING" in auto_hits


def test_rule_engine_hits_medical_term_ci_accident_rules():
    _, _, medical_results = _prepare_case("million_medical_case.json")
    medical_hits = _hit_ids(medical_results)
    assert "R0_RENEWAL_NOT_GUARANTEED" in medical_hits
    assert "R0_MEDICAL_EXTERNAL_DRUG_MISSING" in medical_hits

    _, _, term_results = _prepare_case("term_life_case.json")
    term_hits = _hit_ids(term_results)
    assert "R0_TERM_LIFE_PERIOD_MISMATCH" in term_hits
    assert "R0_DISCLOSURE_WEAKENED_BY_SALES" in term_hits

    _, _, ci_results = _prepare_case("critical_illness_case.json")
    ci_hits = _hit_ids(ci_results)
    assert "R0_CI_MILD_MODERATE_WEAK" in ci_hits
    assert "R0_CI_HIGH_FREQ_COVERAGE_WEAK" in ci_hits

    _, _, accident_results = _prepare_case("accident_case.json")
    accident_hits = _hit_ids(accident_results)
    assert "R0_HIGH_RISK_ACTIVITY_EXCLUSION" in accident_hits
    assert "R0_SALES_WEAKEN_EXCLUSION" in accident_hits


def test_rule_engine_marks_null_values_as_insufficient_for_skip_policy():
    normalized = {
        "product": {
            "product_type": {"value": "critical_illness"},
        },
        "coverage": {
            "critical_illness": {
                "mild_ratio": {"value": None},
                "moderate_ratio": {"value": None},
                "high_freq_mild_coverage_score": {"value": None},
                "high_freq_moderate_coverage_score": {"value": None},
            }
        },
    }
    derived = {
        "score": {
            "ci_high_frequency_coverage": None,
        }
    }

    results = rule_engine_service.run(normalized_input=normalized, derived_features=derived)
    status_by_rule = {item["rule_id"]: item["status"] for item in results}

    assert status_by_rule["R0_CI_MILD_MODERATE_WEAK"] == "insufficient_data"
    assert status_by_rule["R0_CI_HIGH_FREQ_COVERAGE_WEAK"] == "insufficient_data"
