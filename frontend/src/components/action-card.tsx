export function ActionCard({
  action,
}: {
  action: {
    advice_id: string;
    title: string;
    description: string;
    urgency: string;
    source_rule_ids: string[];
  };
}) {
  const urgencyLabel =
    action.urgency === "high" ? "高优先级" : action.urgency === "medium" ? "中优先级" : "低优先级";

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-base font-semibold">{action.title}</h3>
        <span className="rounded-full bg-slate-100 px-2 py-1 text-xs font-semibold text-slate-700">
          {urgencyLabel}
        </span>
      </div>
      <p className="mt-2 text-sm text-slate-700">{action.description}</p>
      <p className="mt-2 text-xs text-slate-500">来源规则：{action.source_rule_ids.join("、") || "无"}</p>
    </article>
  );
}
