"use client";

import { ActionCard } from "@/components/action-card";
import { RiskBadge } from "@/components/risk-badge";
import { ReportPageShell } from "@/components/report-page-shell";
import { toChineseAdviceTitle } from "@/lib/report-utils";

export default function SalesRiskPage() {
  return (
    <ReportPageShell
      title="销售误导页"
      description="展示命中的误导类型、证据原话及对应合同风险，帮助你识别销售话术风险。"
    >
      {(report) => {
        const findings = report.aggregations.mis_selling_findings;
        const evidence = report.report_views.evidence_index;
        const actions = report.report_views.action_suggestions
          .filter((item) => item.source_rule_ids.some((id) => findings.some((f) => f.rule_id === id)))
          .map((item) => ({ ...item, title: toChineseAdviceTitle(item.advice_id, item.title) }));

        return (
          <div className="space-y-4">
            {findings.length === 0 ? (
              <article className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700 shadow-sm">
                当前未命中明显销售误导规则。
              </article>
            ) : (
              findings.map((item) => {
                const relatedEvidence = evidence.filter((ev) => ev.rule_id === item.rule_id);
                return (
                  <article key={item.rule_id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                    <div className="flex items-center justify-between">
                      <h2 className="text-base font-semibold">{item.title}</h2>
                      <RiskBadge level={item.severity} />
                    </div>
                    <p className="mt-2 text-sm text-slate-700">{item.summary}</p>
                    <p className="mt-2 text-xs text-slate-500">合同风险说明：{item.rationale}</p>

                    <div className="mt-3 space-y-2 rounded-md bg-slate-50 p-3">
                      <p className="text-sm font-semibold">原话证据</p>
                      {relatedEvidence.length === 0 ? (
                        <p className="text-xs text-slate-600">暂无直接原话证据。</p>
                      ) : (
                        relatedEvidence.map((ev, idx) => (
                          <p key={`${ev.rule_id}-${idx}`} className="text-xs text-slate-700">
                            - {ev.snippet ?? String(ev.value ?? "无")}
                          </p>
                        ))
                      )}
                    </div>
                  </article>
                );
              })
            )}

            {actions.length > 0 && (
              <section className="space-y-3">
                <h2 className="text-lg font-semibold">建议动作</h2>
                {actions.map((item) => (
                  <ActionCard key={item.advice_id} action={item} />
                ))}
              </section>
            )}
          </div>
        );
      }}
    </ReportPageShell>
  );
}
