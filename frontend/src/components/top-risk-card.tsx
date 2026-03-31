import { RiskBadge } from "@/components/risk-badge";

export function TopRiskCard({
  item,
}: {
  item: {
    rule_id: string;
    title: string;
    severity: string;
    summary: string;
    confidence: number;
  };
}) {
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-base font-semibold">{item.title}</h3>
        <RiskBadge level={item.severity} />
      </div>
      <p className="mt-2 text-sm text-slate-700">{item.summary}</p>
      <p className="mt-2 text-xs text-slate-500">
        规则ID：{item.rule_id} | 置信度：{Math.round(item.confidence * 100)}%
      </p>
    </article>
  );
}
