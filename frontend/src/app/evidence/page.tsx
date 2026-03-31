"use client";

import { EvidenceAccordion } from "@/components/evidence-accordion";
import { ReportPageShell } from "@/components/report-page-shell";
import { groupEvidenceByRuleId } from "@/lib/report-utils";

export default function EvidencePage() {
  return (
    <ReportPageShell
      title="证据页"
      description="按规则查看证据来源。默认简洁展示，展开后可查看公式、输入字段和技术细节。"
    >
      {(report) => {
        const grouped = groupEvidenceByRuleId(report.report_views.evidence_index);

        if (grouped.length === 0) {
          return (
            <article className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700 shadow-sm">
              暂无可展示证据。
            </article>
          );
        }

        return <EvidenceAccordion groups={grouped} />;
      }}
    </ReportPageShell>
  );
}
