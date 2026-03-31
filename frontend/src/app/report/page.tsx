"use client";

import { useState } from "react";

import { ActionCard } from "@/components/action-card";
import { useReportState } from "@/components/report-state-provider";
import { RiskDimensionCard } from "@/components/risk-dimension-card";
import { SummaryHeader } from "@/components/summary-header";
import { TopRiskCard } from "@/components/top-risk-card";
import { ReportPageShell } from "@/components/report-page-shell";
import { getCaseSnapshot, resumeReviewExecution, submitReviewApproval } from "@/lib/api-client";
import {
  buildHeadline,
  isRuleExecutionPendingReview,
  RISK_DIMENSION_LABELS,
  toChineseAdviceTitle,
} from "@/lib/report-utils";
import type { ReportOutput } from "@/types/report";

export default function ReportHomePage() {
  const { caseId, setReportData } = useReportState();
  const [resumeLoading, setResumeLoading] = useState(false);
  const [resumeError, setResumeError] = useState<string | null>(null);

  const handleApproveAndResume = async () => {
    if (!caseId) {
      setResumeError("未找到当前 case_id，请先重新上传并分析。");
      return;
    }

    setResumeLoading(true);
    setResumeError(null);

    try {
      const snapshot = await getCaseSnapshot(caseId);
      const data = snapshot.data as Record<string, unknown>;
      const executionId =
        (data.execution_id as string | undefined) ??
        ((data.graph_state as Record<string, unknown> | undefined)?.execution_id as string | undefined);

      if (!executionId) {
        setResumeError("未找到 execution_id，无法继续执行。请重新运行一次分析。");
        return;
      }

      await submitReviewApproval({ executionId });
      await resumeReviewExecution(executionId);

      const refreshed = await getCaseSnapshot(caseId);
      const report = refreshed.data.report as ReportOutput | undefined;
      if (!report) {
        setResumeError("已触发继续执行，但暂未拿到最新报告，请稍后刷新。");
        return;
      }

      setReportData(caseId, {
        ...report,
        debug: {
          ...(report.debug ?? {}),
          pipeline_status: refreshed.status,
        },
      });
    } catch (err) {
      setResumeError(err instanceof Error ? err.message : "继续执行失败，请稍后重试。");
    } finally {
      setResumeLoading(false);
    }
  };

  return (
    <ReportPageShell
      title="报告首页"
      description="这是你的验单体检总览，重点展示总体风险、三大问题和优先处理动作。"
    >
      {(report) => {
        const dimensions = report.aggregations.risk_dimensions;
        const pendingReview = isRuleExecutionPendingReview(report);
        const actions = report.report_views.action_suggestions.slice(0, 3).map((item) => ({
          ...item,
          title: toChineseAdviceTitle(item.advice_id, item.title),
        }));

        return (
          <div className="space-y-5">
            <SummaryHeader
              title="保险验单体检结果"
              subtitle={`Case ID: ${report.meta.case_id}`}
              headline={buildHeadline(report)}
            />

            {pendingReview && (
              <div className="space-y-3 rounded-xl border border-amber-300 bg-amber-50 p-3">
                <p className="text-sm text-amber-800">
                  当前流程停在“人工复核”节点，规则引擎尚未执行。请先补齐关键字段并完成复核后再继续。
                </p>
                <button
                  type="button"
                  onClick={handleApproveAndResume}
                  disabled={resumeLoading}
                  className="rounded-md bg-amber-600 px-3 py-2 text-sm font-semibold text-white disabled:opacity-60"
                >
                  {resumeLoading ? "继续执行中..." : "复核通过并继续执行"}
                </button>
                {resumeError && <p className="text-sm text-red-700">{resumeError}</p>}
              </div>
            )}

            <section className="grid gap-3 md:grid-cols-5">
              {Object.entries(dimensions).map(([key, value]) => (
                <RiskDimensionCard key={key} label={RISK_DIMENSION_LABELS[key] ?? key} score={value} />
              ))}
            </section>

            <section className="grid gap-4 md:grid-cols-3">
              {report.report_views.top_3_risks.map((item) => (
                <TopRiskCard key={item.rule_id} item={item} />
              ))}
            </section>

            <section className="space-y-3">
              {report.rule_execution_summary.insufficient_data_count > 0 && (
                <p className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-800">
                  当前有 {report.rule_execution_summary.insufficient_data_count} 条规则因材料不足未能完整判断。建议先到“材料识别页”补齐缺失材料后再复核。
                </p>
              )}
              <h2 className="text-lg font-semibold">当前建议摘要</h2>
              {actions.length === 0 ? (
                <p className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-600">
                  当前没有明确建议动作。
                </p>
              ) : (
                actions.map((action) => <ActionCard key={action.advice_id} action={action} />)
              )}
            </section>
          </div>
        );
      }}
    </ReportPageShell>
  );
}
