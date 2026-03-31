"use client";

import { TopRiskCard } from "@/components/top-risk-card";
import { ReportPageShell } from "@/components/report-page-shell";
import { PRODUCT_LABELS } from "@/lib/report-utils";

const moduleTips: Record<string, string> = {
  million_medical: "关注续保条件、院外药责任和特殊门诊覆盖。",
  critical_illness: "关注轻中症结构与高频病种覆盖率。",
  accident: "关注意外医疗报销范围和免赔额设置。",
  term_life: "关注保障期限是否覆盖家庭责任期。",
  annuity_or_wealth: "关注现金价值回收率与保证/非保证收益区分。",
  auto: "关注三者险保额与附加责任完整性。",
};

export default function LineSpecificPage() {
  return (
    <ReportPageShell
      title="险种专项页"
      description="根据识别险种展示专项核验重点，优先呈现与你当前保单最相关的风险。"
    >
      {(report) => {
        const type = report.input_summary.detected_product_types[0] ?? "unknown";
        const label = PRODUCT_LABELS[type] ?? type;
        const moduleData = report.aggregations.by_product_module[type] ?? { rule_count: 0, rule_ids: [] };

        const related = report.aggregations.top_risks.filter((item) =>
          moduleData.rule_ids.includes(item.rule_id)
        );

        return (
          <div className="space-y-4">
            <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="text-lg font-semibold">当前识别险种：{label}</h2>
              <p className="mt-2 text-sm text-slate-700">专项关注点：{moduleTips[type] ?? "请结合通用体检页查看关键风险。"}</p>
              <p className="mt-2 text-sm text-slate-600">专项关联规则数：{moduleData.rule_count}</p>
            </article>

            <section className="grid gap-4 md:grid-cols-2">
              {(related.length > 0 ? related : report.aggregations.top_risks.slice(0, 4)).map((item) => (
                <TopRiskCard key={item.rule_id} item={item} />
              ))}
            </section>
          </div>
        );
      }}
    </ReportPageShell>
  );
}
