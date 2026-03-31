from app.core.settings import get_settings
from app.services.rule_loader import RuleLoaderService


def test_rule_loader_loads_r0_rules():
    settings = get_settings()
    loader = RuleLoaderService(config_root=settings.config_root)
    rules = loader.load_rules(ruleset_ids=["r0_core"])

    rule_ids = {r["rule_id"] for r in rules}
    assert "R0_RENEWAL_NOT_GUARANTEED" in rule_ids
    assert "R0_SURRENDER_LOSS_HIGH_5Y" in rule_ids
    assert "R0_WEALTH_DEPOSIT_PITCH" in rule_ids
    assert "R0_AUTO_TPL_LOW_LIMIT" in rule_ids
    assert "R0_CI_HIGH_FREQ_COVERAGE_WEAK" in rule_ids
    assert "R0_AUTO_ALL_RISK_MISLEADING" in rule_ids
    assert len(rules) >= 18
