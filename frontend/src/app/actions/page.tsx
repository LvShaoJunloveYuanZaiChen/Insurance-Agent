"use client";

import { ActionCard } from "@/components/action-card";
import { ReportPageShell } from "@/components/report-page-shell";
import { groupActionsByUrgency, toChineseAdviceTitle } from "@/lib/report-utils";

export default function ActionsPage() {
  return (
    <ReportPageShell
      title="建议动作页"
      description="按优先级组织建议动作，帮助你明确下一步最该做什么。"
    >
      {(report) => {
        const localized = report.report_views.action_suggestions.map((item) => ({
          ...item,
          title: toChineseAdviceTitle(item.advice_id, item.title),
        }));
        const grouped = groupActionsByUrgency(localized);

        const sections: Array<{ key: string; title: string; items: typeof localized }> = [
          { key: "high", title: "高优先级", items: grouped.high },
          { key: "medium", title: "中优先级", items: grouped.medium },
          { key: "low", title: "低优先级", items: grouped.low },
          { key: "other", title: "其他", items: grouped.other },
        ];

        return (
          <div className="space-y-5">
            {sections.map((section) => (
              <section key={section.key} className="space-y-3">
                <h2 className="text-lg font-semibold">{section.title}</h2>
                {section.items.length === 0 ? (
                  <p className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-600 shadow-sm">
                    暂无此优先级动作。
                  </p>
                ) : (
                  section.items.map((item) => <ActionCard key={`${section.key}-${item.advice_id}`} action={item} />)
                )}
              </section>
            ))}
          </div>
        );
      }}
    </ReportPageShell>
  );
}
