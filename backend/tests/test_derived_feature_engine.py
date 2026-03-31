from app.services.derived_feature_engine import derived_feature_engine


def test_derived_feature_engine_core_fields():
    normalized_input = {
        "premium": {"annual_premium": {"value": 20000}},
        "cash_value": {"year_3": {"value": 22000}, "year_5": {"value": 60000}},
        "product": {"coverage_end_age": {"value": 55}},
        "user_profile": {
            "responsibility_end_age": {"value": 65},
            "occupation_class": {"value": "A"},
        },
        "underwriting": {"occupation_class": {"value": "C"}},
        "coverage": {
            "critical_illness": {
                "has_mild": {"value": True},
                "has_moderate": {"value": True},
                "mild_ratio": {"value": 0.3},
                "moderate_ratio": {"value": 0.2},
                "high_freq_mild_coverage_score": {"value": 0.8},
                "high_freq_moderate_coverage_score": {"value": 0.6},
            }
        },
        "sales_evidence": {"chat_text": {"value": "这就是像存款，保本保息，收益确定，100%赔"}},
    }

    derived = derived_feature_engine.compute(normalized_input)

    assert derived["ratio"]["cash_value_to_paid_year_3"] == 22000 / 60000
    assert derived["amount"]["surrender_loss_year_5"] == 40000
    assert derived["ratio"]["coverage_period_matches_responsibility"] == 55 / 65
    assert derived["ratio"]["occupation_match"] == 0.0
    assert derived["score"]["ci_high_frequency_coverage"] == 0.7
    assert derived["sales_evidence"]["risk_phrases"]["deposit_like_pitch"] is True
    assert derived["sales_evidence"]["risk_phrases"]["guaranteed_return_pitch"] is True
    assert derived["sales_evidence"]["risk_phrases"]["absolute_claim_promise"] is True
