export function RiskBadge({ level }: { level: string }) {
  const style =
    level === "high"
      ? "bg-red-100 text-red-700"
      : level === "medium"
        ? "bg-amber-100 text-amber-700"
        : "bg-emerald-100 text-emerald-700";

  return (
    <span className={`rounded-full px-2 py-1 text-xs font-semibold ${style}`}>
      {level === "high" ? "高风险" : level === "medium" ? "中风险" : "低风险"}
    </span>
  );
}
