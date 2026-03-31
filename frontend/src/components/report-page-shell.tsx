"use client";

import type { ReactNode } from "react";

import type { ReportOutput } from "@/types/report";
import { EmptyReportState } from "@/components/empty-report-state";
import { useReportState } from "@/components/report-state-provider";

export function ReportPageShell({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: (report: ReportOutput) => ReactNode;
}) {
  const { report } = useReportState();

  if (!report) {
    return <EmptyReportState />;
  }

  return (
    <section className="space-y-5">
      <header className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-bold">{title}</h1>
        <p className="mt-2 text-sm text-slate-700">{description}</p>
        <p className="mt-2 text-xs text-amber-700">
          本工具为消费者自查工具，不构成法律、理赔、投资建议；最终以保险合同、核保记录和保险公司审核为准。
        </p>
      </header>
      {children(report)}
    </section>
  );
}
