from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class RuleLoaderService:
    """Load rule sets from YAML manifest and rule files."""

    def __init__(self, config_root: Path) -> None:
        self.config_root = config_root

    def load_rules(self, ruleset_ids: list[str] | None = None) -> list[dict[str, Any]]:
        """Load and flatten enabled rules from config/rules.

        Args:
            ruleset_ids: optional whitelist of ruleset ids.
        """

        manifest_path = self.config_root / "rules" / "manifest.yaml"
        if not manifest_path.exists():
            return []

        with manifest_path.open("r", encoding="utf-8") as f:
            manifest = yaml.safe_load(f) or {}

        rules: list[dict[str, Any]] = []
        for ruleset in manifest.get("rulesets", []):
            rid = ruleset.get("id")
            if ruleset_ids and rid not in ruleset_ids:
                continue
            if not ruleset.get("enabled", True):
                continue

            rule_file = ruleset.get("file")
            if not rule_file:
                continue

            path = self.config_root / "rules" / rule_file
            if not path.exists():
                continue

            with path.open("r", encoding="utf-8") as rf:
                payload = yaml.safe_load(rf) or {}

            for rule in payload.get("rules", []):
                rule_copy = dict(rule)
                rule_copy.setdefault("rule_version", payload.get("version", "0.1.0"))
                rule_copy.setdefault("ruleset_id", rid)
                rules.append(rule_copy)

        return rules
