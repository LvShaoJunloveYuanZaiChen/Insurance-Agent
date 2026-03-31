from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.settings import get_settings
from app.schemas.report import (
    EvidenceIndexItem,
    InputSummary,
    RecommendedAction,
    ReportMeta,
    ReportOutput,
    ReportViews,
    RuleExecutionSummary,
)
from app.schemas.rule import RuleResult, RuleStatus
from app.services.derived_feature_engine import derived_feature_engine
from app.services.report_aggregation_service import ReportAggregationService


class ReportBuilder:
    """Build standardized report output from rule execution artifacts."""

    def __init__(self, config_root: Path) -> None:
        self.aggregation_service = ReportAggregationService(config_root=config_root)

    def generate(
        self,
        *,
        case_id: str,
        normalized_input: dict[str, Any],
        derived_features: dict[str, Any],
        rule_results_payload: list[dict[str, Any]],
        classified_documents: list[dict[str, Any]],
        trace: list[str] | None = None,
    ) -> ReportOutput:
        """Create final report payload with stable top-level schema.

        TODO(stage-7):
        - add PDF report export adapter.
        - add multi-policy comparison summary and version timeline.
        - add hooks for manual-review backend annotations.
        """

        rule_results = [RuleResult.model_validate(item) for item in rule_results_payload]

        input_summary_dict = self.aggregation_service.build_input_summary(
            normalized_input=normalized_input,
            classified_documents=classified_documents,
        )
        input_summary = InputSummary.model_validate(input_summary_dict)

        execution_summary_dict = self.aggregation_service.build_rule_execution_summary(rule_results)
        rule_execution_summary = RuleExecutionSummary.model_validate(execution_summary_dict)

        aggregations = self.aggregation_service.build_aggregations(
            rule_results=rule_results,
            input_summary=input_summary_dict,
        )

        evidence_index = self.build_evidence_index(
            rule_results=rule_results,
            normalized_input=normalized_input,
            derived_features=derived_features,
            classified_documents=classified_documents,
        )

        report_views = self.build_report_views(
            input_summary=input_summary,
            execution_summary=rule_execution_summary,
            aggregations=aggregations,
            evidence_index=evidence_index,
        )

        return ReportOutput(
            meta=ReportMeta(case_id=case_id, generated_at=datetime.now(timezone.utc)),
            input_summary=input_summary,
            rule_execution_summary=rule_execution_summary,
            rule_results=rule_results,
            aggregations=aggregations,
            report_views=report_views,
            debug={
                "trace": trace or [],
                "derived_features_meta": derived_features.get("_meta", {}),
            },
        )

    def compose_final_output(
        self,
        *,
        case_id: str,
        input_summary: dict[str, Any],
        rule_execution_summary: dict[str, Any],
        rule_results_payload: list[dict[str, Any]],
        aggregations: dict[str, Any],
        report_views_payload: dict[str, Any],
        derived_features: dict[str, Any],
        trace: list[str] | None = None,
    ) -> ReportOutput:
        """Compose final report from pre-aggregated sections.

        This is used by LangGraph `finalize_output` node to avoid duplicating
        aggregation logic that already happened in `aggregate_report`.
        """

        return ReportOutput(
            meta=ReportMeta(case_id=case_id, generated_at=datetime.now(timezone.utc)),
            input_summary=InputSummary.model_validate(input_summary),
            rule_execution_summary=RuleExecutionSummary.model_validate(rule_execution_summary),
            rule_results=[RuleResult.model_validate(item) for item in rule_results_payload],
            aggregations=aggregations,
            report_views=ReportViews.model_validate(report_views_payload),
            debug={
                "trace": trace or [],
                "derived_features_meta": derived_features.get("_meta", {}),
            },
        )

    def build_report_views(
        self,
        *,
        input_summary: InputSummary,
        execution_summary: RuleExecutionSummary,
        aggregations: dict[str, Any],
        evidence_index: list[EvidenceIndexItem],
    ) -> ReportViews:
        """Build page-level stable report views from aggregations and results."""

        top_3 = aggregations.get("top_risks", [])[:3]
        recommended_actions = [RecommendedAction.model_validate(item) for item in aggregations.get("recommended_actions", [])]

        executive_summary = {
            "case_overview": {
                "document_count": input_summary.document_count,
                "detected_product_types": input_summary.detected_product_types,
                "material_completeness_score": input_summary.material_completeness_score,
            },
            "risk_overview": {
                "hit_count": execution_summary.hit_count,
                "high_risk_hit_count": execution_summary.high_risk_hit_count,
            },
            "compliance_notice": [
                "本工具为消费者自查工具，不构成法律、理赔或投资建议。",
                "销售误导相关结论为“存在风险/建议核实”，并非最终认定。",
                "最终结论以保险合同原文、核保记录及保险公司审核为准。",
            ],
        }

        return ReportViews(
            executive_summary=executive_summary,
            risk_summary=aggregations.get("risk_dimensions", {}),
            top_3_risks=top_3,
            universal_review={
                "all_hit_rule_ids": [item.get("rule_id") for item in aggregations.get("top_risks", [])],
                "material_flags": input_summary.material_flags,
            },
            product_special_review={
                "by_product_module": aggregations.get("by_product_module", {}),
            },
            mis_selling_review={
                "findings": aggregations.get("mis_selling_findings", []),
            },
            action_suggestions=recommended_actions,
            evidence_index=evidence_index,
        )

    def build_evidence_index(
        self,
        *,
        rule_results: list[RuleResult],
        normalized_input: dict[str, Any],
        derived_features: dict[str, Any],
        classified_documents: list[dict[str, Any]],
    ) -> list[EvidenceIndexItem]:
        """Build evidence drilldown index with doc evidence or derived formula explanation."""

        doc_map = {item.get("document_id"): item for item in classified_documents}
        evidence_items: list[EvidenceIndexItem] = []

        for rule in rule_results:
            if rule.status not in {RuleStatus.hit, RuleStatus.insufficient_data}:
                continue
            for ev in rule.evidence:
                item = EvidenceIndexItem(rule_id=rule.rule_id, evidence_field=ev.field, value=ev.value)

                if ev.field.startswith("normalized_input."):
                    source = self._resolve_source(normalized_input, ev.field)
                    if source:
                        doc = doc_map.get(source.get("document_id"), {})
                        item.doc_name = source.get("filename") or doc.get("filename")
                        item.page = source.get("page")
                        item.snippet = source.get("quote")
                elif ev.field.startswith("derived_features."):
                    formula_info = derived_feature_engine.explain(ev.field)
                    if formula_info:
                        item.formula = formula_info.get("formula")
                        item.inputs = formula_info.get("inputs", [])
                        item.derived_explanation = formula_info.get("explanation")

                evidence_items.append(item)

        return evidence_items

    def _resolve_source(self, normalized_input: dict[str, Any], field_path: str) -> dict[str, Any] | None:
        """Resolve evidence source from normalized FieldValue wrapper path.

        Rule evidence fields typically end with `.value`. This function maps that
        path back to the FieldValue object and returns the first source item.
        """

        base_path = field_path.replace("normalized_input.", "", 1)
        if base_path.endswith(".value"):
            base_path = base_path[: -len(".value")]

        node = self._path_get(normalized_input, base_path)
        if not isinstance(node, dict):
            return None
        source_list = node.get("source")
        if isinstance(source_list, list) and source_list:
            first = source_list[0]
            if isinstance(first, dict):
                return first
        return None

    def _path_get(self, data: dict[str, Any], path: str) -> Any:
        current: Any = data
        for part in path.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current


settings = get_settings()
report_builder_service = ReportBuilder(config_root=settings.config_root)
