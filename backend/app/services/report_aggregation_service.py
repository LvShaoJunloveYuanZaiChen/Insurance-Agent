from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from app.core.settings import get_settings
from app.schemas.rule import RuleResult, RuleStatus


@dataclass(slots=True)
class AdviceTemplate:
    """Advice template loaded from YAML configuration."""

    advice_id: str
    title: str
    description: str
    urgency: str


class ReportAggregationService:
    """Aggregate rule outputs into report-friendly structures.

    This service never re-evaluates risk rules. It only consumes existing
    `rule_results`, `normalized_input`, and `derived_features`.
    """

    SEVERITY_WEIGHT = {"high": 3, "medium": 2, "low": 1}

    CATEGORY_TO_DIMENSION = {
        "renewal": "claim_limitation_risk",
        "medical": "claim_limitation_risk",
        "critical_illness": "claim_limitation_risk",
        "exclusions": "claim_limitation_risk",
        "disclosure": "claim_limitation_risk",
        "auto": "claim_limitation_risk",
        "wealth": "surrender_or_fund_loss_risk",
        "cash_value": "surrender_or_fund_loss_risk",
        "sales_misleading": "mis_selling_risk",
        "suitability": "suitability_risk",
        "material": "material_completeness_risk",
        "general": "material_completeness_risk",
    }

    def __init__(self, config_root: Path) -> None:
        self.config_root = config_root
        self._advice_templates = self._load_advice_templates()

    def build_input_summary(self, *, normalized_input: dict[str, Any], classified_documents: list[dict[str, Any]]) -> dict[str, Any]:
        """Create input summary from existing case artifacts."""

        doc_types = sorted({str(item.get("doc_type", "unknown")) for item in classified_documents})
        product_types = []
        product_type = normalized_input.get("product", {}).get("product_type", {}).get("value")
        if product_type:
            product_types.append(str(product_type))

        material_score = normalized_input.get("material_completeness", {}).get("score", {}).get("value")
        material_flags = normalized_input.get("material_completeness", {}).get("missing_items", {}).get("value") or []
        if not isinstance(material_flags, list):
            material_flags = [str(material_flags)]

        return {
            "document_count": len(classified_documents),
            "document_types": doc_types,
            "material_completeness_score": material_score,
            "material_flags": [str(item) for item in material_flags],
            "detected_product_types": product_types,
        }

    def build_rule_execution_summary(self, rule_results: list[RuleResult]) -> dict[str, Any]:
        """Create rule execution counters by status and severity."""

        def count(status: RuleStatus) -> int:
            return sum(1 for item in rule_results if item.status == status)

        hit_rules = [item for item in rule_results if item.status == RuleStatus.hit]
        return {
            "total_rules_loaded": len(rule_results),
            "total_rules_executed": len(rule_results),
            "hit_count": count(RuleStatus.hit),
            "not_hit_count": count(RuleStatus.not_hit),
            "insufficient_data_count": count(RuleStatus.insufficient_data),
            "error_count": count(RuleStatus.error),
            "high_risk_hit_count": sum(1 for item in hit_rules if item.severity == "high"),
            "medium_risk_hit_count": sum(1 for item in hit_rules if item.severity == "medium"),
            "low_risk_hit_count": sum(1 for item in hit_rules if item.severity == "low"),
        }

    def build_aggregations(self, *, rule_results: list[RuleResult], input_summary: dict[str, Any]) -> dict[str, Any]:
        """Build aggregation blocks for report views and APIs."""

        hit_rules = [item for item in rule_results if item.status == RuleStatus.hit]

        dimensions = {
            "claim_limitation_risk": 0,
            "surrender_or_fund_loss_risk": 0,
            "mis_selling_risk": 0,
            "suitability_risk": 0,
            "material_completeness_risk": 0,
        }

        for rule in hit_rules:
            dim = self.CATEGORY_TO_DIMENSION.get(rule.category, "material_completeness_risk")
            dimensions[dim] += self.SEVERITY_WEIGHT.get(rule.severity, 1)

        by_module = self._build_by_product_module(hit_rules=hit_rules, detected_product_types=input_summary.get("detected_product_types", []))
        top_risks = self._build_top_risks(hit_rules)
        mis_selling_findings = [item.model_dump(mode="json") for item in hit_rules if item.category == "sales_misleading"]
        recommended_actions = self._build_recommended_actions(hit_rules)

        return {
            "risk_dimensions": dimensions,
            "by_product_module": by_module,
            "top_risks": top_risks,
            "mis_selling_findings": mis_selling_findings,
            "recommended_actions": recommended_actions,
        }

    def _build_by_product_module(self, *, hit_rules: list[RuleResult], detected_product_types: list[str]) -> dict[str, Any]:
        """Group hit rules by product module for product-specific tabs."""

        module_name = detected_product_types[0] if detected_product_types else "unknown"
        return {
            module_name: {
                "rule_count": len(hit_rules),
                "rule_ids": [item.rule_id for item in hit_rules],
            }
        }

    def _build_top_risks(self, hit_rules: list[RuleResult]) -> list[dict[str, Any]]:
        """Sort hit rules by severity and confidence for top risk display."""

        sorted_rules = sorted(
            hit_rules,
            key=lambda item: (self.SEVERITY_WEIGHT.get(item.severity, 0), item.confidence),
            reverse=True,
        )
        return [
            {
                "rule_id": item.rule_id,
                "title": item.title,
                "severity": item.severity,
                "confidence": item.confidence,
                "summary": item.summary,
                "category": item.category,
            }
            for item in sorted_rules
        ]

    def _build_recommended_actions(self, hit_rules: list[RuleResult]) -> list[dict[str, Any]]:
        """Aggregate advice_ids from hit rules with de-duplication and traceability."""

        action_map: dict[str, dict[str, Any]] = {}

        for rule in hit_rules:
            for advice_id in rule.advice_ids:
                template = self._advice_templates.get(advice_id)
                if template is None:
                    template = AdviceTemplate(
                        advice_id=advice_id,
                        title=advice_id,
                        description="No advice template configured.",
                        urgency="medium",
                    )

                existing = action_map.get(advice_id)
                if existing is None:
                    action_map[advice_id] = {
                        "advice_id": advice_id,
                        "title": template.title,
                        "description": template.description,
                        "urgency": template.urgency,
                        "source_rule_ids": [rule.rule_id],
                    }
                else:
                    existing["source_rule_ids"].append(rule.rule_id)

        for item in action_map.values():
            item["source_rule_ids"] = sorted(set(item["source_rule_ids"]))

        return sorted(
            action_map.values(),
            key=lambda item: ({"high": 3, "medium": 2, "low": 1}.get(item["urgency"], 0), len(item["source_rule_ids"])),
            reverse=True,
        )

    def _load_advice_templates(self) -> dict[str, AdviceTemplate]:
        """Load advice templates from config/advice/templates.yaml."""

        path = self.config_root / "advice" / "templates.yaml"
        if not path.exists():
            return {}

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        templates: dict[str, AdviceTemplate] = {}
        for advice_id, payload in (data.get("advice_templates", {}) or {}).items():
            templates[advice_id] = AdviceTemplate(
                advice_id=advice_id,
                title=str(payload.get("title", advice_id)),
                description=str(payload.get("description", "")),
                urgency=str(payload.get("urgency", "medium")),
            )
        return templates


settings = get_settings()
report_aggregation_service = ReportAggregationService(config_root=settings.config_root)
