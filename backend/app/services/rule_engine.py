from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.settings import get_settings
from app.schemas.rule import RuleStatus
from app.services.rule_loader import RuleLoaderService


@dataclass(slots=True)
class EvalContext:
    """Rule evaluation context."""

    normalized_input: dict[str, Any]
    derived_features: dict[str, Any]


class RuleEngineService:
    """Config-driven rule engine with boolean tree conditions."""

    def __init__(self, config_root: Path) -> None:
        self.loader = RuleLoaderService(config_root=config_root)

    def run(
        self,
        *,
        normalized_input: dict[str, Any],
        derived_features: dict[str, Any],
        ruleset_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Run all loaded rules against provided context."""

        rules = self.loader.load_rules(ruleset_ids=ruleset_ids)
        ctx = EvalContext(normalized_input=normalized_input, derived_features=derived_features)

        results: list[dict[str, Any]] = []
        for rule in rules:
            try:
                hit, missing_fields = self._eval_tree(
                    tree=rule.get("when", {}),
                    ctx=ctx,
                    missing_policy=rule.get("missing_data_policy", "fail"),
                )
                status = RuleStatus.hit if hit else RuleStatus.not_hit
                if missing_fields and rule.get("missing_data_policy", "fail") == "skip":
                    status = RuleStatus.insufficient_data
                if rule.get("skip", False):
                    status = RuleStatus.skipped

                evidence = self._collect_evidence(ctx, rule.get("evidence_fields", []))
                confidence = self._compute_confidence(base=rule.get("confidence", 0.8), missing_count=len(missing_fields))

                results.append(
                    {
                        "rule_id": rule.get("rule_id", "UNKNOWN_RULE"),
                        "rule_name": rule.get("rule_name", rule.get("title", "Unnamed Rule")),
                        "rule_version": rule.get("rule_version", "0.1.0"),
                        "status": status,
                        "severity": rule.get("severity", "medium"),
                        "confidence": confidence,
                        "category": rule.get("category", "general"),
                        "title": rule.get("title", ""),
                        "summary": rule.get("summary_hit", "") if status == RuleStatus.hit else rule.get("summary_miss", ""),
                        "rationale": self._build_rationale(hit=hit, missing_fields=missing_fields),
                        "evidence": evidence,
                        "advice_ids": rule.get("advice_ids", []),
                        "report_slots": rule.get("report_slots", []),
                        "missing_fields": sorted(set(missing_fields)),
                    }
                )
            except Exception as exc:  # noqa: BLE001 - keep rule-level fault isolation
                results.append(
                    {
                        "rule_id": rule.get("rule_id", "UNKNOWN_RULE"),
                        "rule_name": rule.get("rule_name", "Unnamed Rule"),
                        "rule_version": rule.get("rule_version", "0.1.0"),
                        "status": RuleStatus.error,
                        "severity": rule.get("severity", "medium"),
                        "confidence": 0.0,
                        "category": rule.get("category", "general"),
                        "title": rule.get("title", ""),
                        "summary": "rule execution failed",
                        "rationale": f"Rule execution error: {exc}",
                        "evidence": [],
                        "advice_ids": rule.get("advice_ids", []),
                        "report_slots": rule.get("report_slots", []),
                        "missing_fields": [],
                    }
                )

        return results

    def _eval_tree(self, *, tree: dict[str, Any], ctx: EvalContext, missing_policy: str) -> tuple[bool, list[str]]:
        """Evaluate boolean condition tree supporting all/any/not and leaf conditions."""

        if "all" in tree:
            aggregate_missing: list[str] = []
            for item in tree["all"]:
                ok, miss = self._eval_tree(tree=item, ctx=ctx, missing_policy=missing_policy)
                aggregate_missing.extend(miss)
                if not ok:
                    return False, aggregate_missing
            return True, aggregate_missing

        if "any" in tree:
            aggregate_missing: list[str] = []
            any_ok = False
            for item in tree["any"]:
                ok, miss = self._eval_tree(tree=item, ctx=ctx, missing_policy=missing_policy)
                aggregate_missing.extend(miss)
                any_ok = any_ok or ok
            return any_ok, aggregate_missing

        if "not" in tree:
            ok, miss = self._eval_tree(tree=tree["not"], ctx=ctx, missing_policy=missing_policy)
            return (not ok), miss

        return self._eval_leaf(tree=tree, ctx=ctx, missing_policy=missing_policy)

    def _eval_leaf(self, *, tree: dict[str, Any], ctx: EvalContext, missing_policy: str) -> tuple[bool, list[str]]:
        field = tree.get("field")
        op = tree.get("op")
        if not field or not op:
            return False, []

        left, missing_left = self._resolve_field(ctx, field)
        missing: list[str] = [field] if missing_left else []

        if op.endswith("_field"):
            other_field = tree.get("other_field")
            right, missing_right = self._resolve_field(ctx, other_field)
            if missing_right:
                missing.append(other_field)
            if missing and missing_policy == "pass":
                return True, missing
            if missing and missing_policy in {"fail", "skip"}:
                return False, missing
            base_op = op.replace("_field", "")
            return self._compare(base_op, left, right), missing

        if op == "exists":
            if missing_left and missing_policy == "pass":
                return True, missing
            return (left is not None), missing

        right = tree.get("value")
        if missing_left:
            if missing_policy == "pass":
                return True, missing
            return False, missing

        if op == "contains":
            return self._contains(left, right), missing
        if op == "contains_any":
            return self._contains_any(left, right if isinstance(right, list) else []), missing

        return self._compare(op, left, right), missing

    def _compare(self, op: str, left: Any, right: Any) -> bool:
        if op == "eq":
            return left == right
        if op == "neq":
            return left != right
        if op == "gt":
            return self._to_num(left) > self._to_num(right)
        if op == "gte":
            return self._to_num(left) >= self._to_num(right)
        if op == "lt":
            return self._to_num(left) < self._to_num(right)
        if op == "lte":
            return self._to_num(left) <= self._to_num(right)
        return False

    def _contains(self, left: Any, right: Any) -> bool:
        if isinstance(left, str):
            return str(right).lower() in left.lower()
        if isinstance(left, list):
            return right in left
        return False

    def _contains_any(self, left: Any, candidates: list[Any]) -> bool:
        if isinstance(left, str):
            l = left.lower()
            return any(str(item).lower() in l for item in candidates)
        if isinstance(left, list):
            return any(item in left for item in candidates)
        return False

    def _resolve_field(self, ctx: EvalContext, field: str | None) -> tuple[Any, bool]:
        if not field:
            return None, True

        if field.startswith("normalized_input."):
            value, missing = self._path_get(ctx.normalized_input, field.replace("normalized_input.", "", 1))
            return self._apply_missing_semantics(value=value, missing=missing)
        if field.startswith("derived_features."):
            value, missing = self._path_get(ctx.derived_features, field.replace("derived_features.", "", 1))
            return self._apply_missing_semantics(value=value, missing=missing)

        # Fallback tries normalized first, then derived.
        value, missing = self._path_get(ctx.normalized_input, field)
        if not missing:
            return self._apply_missing_semantics(value=value, missing=False)
        value, missing = self._path_get(ctx.derived_features, field)
        return self._apply_missing_semantics(value=value, missing=missing)

    def _apply_missing_semantics(self, *, value: Any, missing: bool) -> tuple[Any, bool]:
        """Treat explicit null/empty placeholders as missing dependencies.

        Normalized schema keeps field paths stable by storing placeholders with
        `value=None`. For rule evaluation this should be interpreted as missing
        input, otherwise skip-policy rules are silently downgraded to not-hit.
        """

        if missing:
            return None, True
        if value is None:
            return None, True
        if isinstance(value, str) and value.strip() == "":
            return None, True
        if isinstance(value, (list, dict)) and len(value) == 0:
            return None, True
        return value, False

    def _path_get(self, data: dict[str, Any], path: str) -> tuple[Any, bool]:
        current: Any = data
        for key in path.split("."):
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None, True
        return current, False

    def _to_num(self, value: Any) -> float:
        if isinstance(value, (int, float)):
            return float(value)
        return float("nan")

    def _collect_evidence(self, ctx: EvalContext, evidence_fields: list[str]) -> list[dict[str, Any]]:
        evidence: list[dict[str, Any]] = []
        for path in evidence_fields:
            value, missing = self._resolve_field(ctx, path)
            evidence.append({"field": path, "value": value, "missing": missing})
        return evidence

    def _compute_confidence(self, *, base: float, missing_count: int) -> float:
        penalty = min(0.5, 0.05 * missing_count)
        return max(0.0, min(1.0, float(base) - penalty))

    def _build_rationale(self, *, hit: bool, missing_fields: list[str]) -> str:
        if hit and not missing_fields:
            return "Conditions satisfied without missing dependencies."
        if hit and missing_fields:
            return f"Conditions satisfied with missing dependencies: {', '.join(sorted(set(missing_fields)))}"
        if not hit and missing_fields:
            return f"Conditions not satisfied; missing dependencies: {', '.join(sorted(set(missing_fields)))}"
        return "Conditions not satisfied."


settings = get_settings()
rule_engine_service = RuleEngineService(config_root=settings.config_root)
