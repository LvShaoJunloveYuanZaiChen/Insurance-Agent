"use client";

import { MaterialCompletenessCard } from "@/components/material-completeness-card";
import { ReportPageShell } from "@/components/report-page-shell";
import { PRODUCT_LABELS } from "@/lib/report-utils";

export default function MaterialRecognitionPage() {
  return (
    <ReportPageShell
      title="材料识别页"
      description="本页展示系统识别到的材料类型、险种与完整度，帮助你判断是否需要补件。"
    >
      {(report) => (
        <div className="grid gap-4 md:grid-cols-2">
          <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="text-base font-semibold">已识别文档类型</h2>
            <ul className="mt-2 space-y-1 text-sm text-slate-700">
              {report.input_summary.document_types.map((type) => (
                <li key={type}>- {type}</li>
              ))}
            </ul>
          </article>

          <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="text-base font-semibold">检测到的险种</h2>
            <p className="mt-2 text-sm text-slate-700">
              {report.input_summary.detected_product_types.length > 0
                ? report.input_summary.detected_product_types
                    .map((type) => PRODUCT_LABELS[type] ?? type)
                    .join("、")
                : "暂未识别"}
            </p>
          </article>

          <MaterialCompletenessCard
            score={report.input_summary.material_completeness_score}
            flags={report.input_summary.material_flags}
          />

          <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="text-base font-semibold">缺失材料提示</h2>
            {report.input_summary.material_flags.length === 0 ? (
              <p className="mt-2 text-sm text-emerald-700">当前材料未发现明显缺失项。</p>
            ) : (
              <ul className="mt-2 space-y-1 text-sm text-red-700">
                {report.input_summary.material_flags.map((item) => (
                  <li key={item}>- {item}</li>
                ))}
              </ul>
            )}
          </article>
        </div>
      )}
    </ReportPageShell>
  );
}
