import type { EvidenceIndexItem, ReportOutput, RuleResult } from "@/types/report";

export const RISK_DIMENSION_LABELS: Record<string, string> = {
  claim_limitation_risk: "理赔限制风险",
  surrender_or_fund_loss_risk: "退保/资金损失风险",
  mis_selling_risk: "销售误导风险",
  suitability_risk: "适配性风险",
  material_completeness_risk: "材料完整性风险",
};

export const PRODUCT_LABELS: Record<string, string> = {
  million_medical: "百万医疗险",
  critical_illness: "重疾险",
  accident: "意外险",
  term_life: "定期寿险",
  annuity_or_wealth: "理财险",
  auto: "车险",
  unknown: "未知险种",
};

export function isRuleExecutionPendingReview(report: ReportOutput): boolean {
  const status = report.debug?.pipeline_status;
  const stoppedAtReview = (report.debug?.trace ?? []).includes("node:human_review:pending");
  return (status === "human_review_required" || stoppedAtReview) && report.rule_execution_summary.total_rules_loaded === 0;
}

export function toChineseAdviceTitle(adviceId: string, fallback: string): string {
  const map: Record<string, string> = {
    advice_check_renewal_clause: "重点核对续保条款",
    advice_check_cash_value_table: "核对现金价值与退保损失",
    advice_compare_guaranteed_vs_nonguaranteed: "区分保证收益与演示收益",
    advice_extend_term_life_period: "重新评估保障期限",
    advice_raise_tpl_limit: "提高三者险保额",
    advice_review_health_disclosure: "复核健康告知信息",
    advice_check_medical_drug_coverage: "补齐外购药与特药责任",
    advice_improve_ci_structure: "优化轻中症保障结构",
    advice_check_ci_disease_list: "核查高发病种覆盖",
    advice_verify_occupation_disclosure: "核验职业告知信息",
    advice_review_exclusion_scope: "核对免责条款范围",
    advice_add_out_of_medicare_cover: "评估增加医保外用药责任",
    advice_recheck_exclusion_with_agent: "逐条确认免责边界",
    advice_recheck_auto_coverage_scope: "复核车险责任边界",
    advice_preserve_sales_evidence: "保留销售沟通证据",
  };
  return map[adviceId] ?? fallback;
}

export function buildHeadline(report: ReportOutput): string {
  if (isRuleExecutionPendingReview(report)) {
    return "当前处于人工复核待确认状态，规则引擎尚未执行；本页“0风险”不代表保单没有风险。";
  }

  const high = report.rule_execution_summary.high_risk_hit_count;
  const totalHit = report.rule_execution_summary.hit_count;
  const top = report.aggregations.top_risks[0];

  if (high >= 2) {
    return `本次验单发现 ${high} 项高风险问题，建议优先处理“${top?.title ?? "关键风险"}”。`;
  }
  if (totalHit > 0) {
    return `本次验单共发现 ${totalHit} 项风险，建议先处理“${top?.title ?? "重点问题"}”。`;
  }
  return "当前未发现明确命中风险规则，但建议继续补齐材料并复核关键信息。";
}

export function getHitRules(report: ReportOutput): RuleResult[] {
  return report.rule_results.filter((item) => item.status === "hit");
}

export function groupEvidenceByRuleId(items: EvidenceIndexItem[]): Array<{ ruleId: string; items: EvidenceIndexItem[] }> {
  const map = new Map<string, EvidenceIndexItem[]>();

  for (const item of items) {
    const key = item.rule_id;
    if (!map.has(key)) {
      map.set(key, []);
    }
    map.get(key)?.push(item);
  }

  return Array.from(map.entries()).map(([ruleId, grouped]) => ({
    ruleId,
    items: grouped,
  }));
}

export function groupActionsByUrgency(actions: ReportOutput["report_views"]["action_suggestions"]) {
  return {
    high: actions.filter((item) => item.urgency === "high"),
    medium: actions.filter((item) => item.urgency === "medium"),
    low: actions.filter((item) => item.urgency === "low"),
    other: actions.filter((item) => !["high", "medium", "low"].includes(item.urgency)),
  };
}
