export function RiskDimensionCard({
  label,
  score,
}: {
  label: string;
  score: number;
}) {
  const tone = score >= 6 ? "text-red-700" : score >= 3 ? "text-amber-700" : "text-emerald-700";

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <p className="text-sm text-slate-600">{label}</p>
      <p className={`mt-2 text-2xl font-bold ${tone}`}>{score}</p>
    </article>
  );
}
