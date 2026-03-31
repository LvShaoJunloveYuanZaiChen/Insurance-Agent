"use client";

import { ReportPageShell } from "@/components/report-page-shell";
import { getHitRules } from "@/lib/report-utils";

export default function CheckupPage() {
  return (
    <ReportPageShell
      title="通用体检页"
      description="把规则结果按用户可读栏目组织，帮助你理解保障边界、理赔限制和适配性问题。"
    >
      {(report) => {
        const hitRules = getHitRules(report);

        const sections = {
          protect: hitRules.filter((item) => item.category !== "sales_misleading").slice(0, 3),
          noProtect: hitRules.filter((item) => item.category === "renewal" || item.category === "auto"),
          misunderstood: hitRules.filter((item) => item.category === "sales_misleading"),
          claimBlockers: hitRules.filter((item) => item.category === "renewal" || item.category === "auto"),
          suitability: hitRules.filter((item) => item.category === "suitability"),
          materialPending: report.input_summary.material_flags,
        };

        return (
          <div className="grid gap-4 md:grid-cols-2">
            <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="font-semibold">保什么</h2>
              <ul className="mt-2 space-y-1 text-sm text-slate-700">
                {sections.protect.length > 0 ? sections.protect.map((item) => <li key={item.rule_id}>- {item.title}</li>) : <li>- 暂无明显优势项</li>}
              </ul>
            </article>

            <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="font-semibold">不保什么/限制条件</h2>
              <ul className="mt-2 space-y-1 text-sm text-slate-700">
                {sections.noProtect.length > 0 ? sections.noProtect.map((item) => <li key={item.rule_id}>- {item.summary}</li>) : <li>- 未发现明显限制项</li>}
              </ul>
            </article>

            <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="font-semibold">容易误解的地方</h2>
              <ul className="mt-2 space-y-1 text-sm text-slate-700">
                {sections.misunderstood.length > 0 ? sections.misunderstood.map((item) => <li key={item.rule_id}>- {item.title}</li>) : <li>- 未发现明显误导信号</li>}
              </ul>
            </article>

            <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="font-semibold">容易赔不了的地方</h2>
              <ul className="mt-2 space-y-1 text-sm text-slate-700">
                {sections.claimBlockers.length > 0 ? sections.claimBlockers.map((item) => <li key={item.rule_id}>- {item.summary}</li>) : <li>- 暂无</li>}
              </ul>
            </article>

            <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="font-semibold">适配性简述</h2>
              <ul className="mt-2 space-y-1 text-sm text-slate-700">
                {sections.suitability.length > 0 ? sections.suitability.map((item) => <li key={item.rule_id}>- {item.summary}</li>) : <li>- 暂未发现明显不匹配项</li>}
              </ul>
            </article>

            <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="font-semibold">材料缺失与待核实项</h2>
              <ul className="mt-2 space-y-1 text-sm text-slate-700">
                {sections.materialPending.length > 0 ? sections.materialPending.map((item) => <li key={item}>- {item}</li>) : <li>- 当前暂无明显缺失</li>}
              </ul>
            </article>
          </div>
        );
      }}
    </ReportPageShell>
  );
}
