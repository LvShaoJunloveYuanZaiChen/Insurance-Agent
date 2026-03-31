export function MaterialCompletenessCard({
  score,
  flags,
}: {
  score: number | null;
  flags: string[];
}) {
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="text-base font-semibold">材料完整度</h3>
      <p className="mt-2 text-2xl font-bold text-slate-900">
        {score === null ? "未计算" : `${Math.round(score * 100)} 分`}
      </p>
      <p className="mt-2 text-sm text-slate-700">缺失项：{flags.length > 0 ? flags.join("、") : "暂无明显缺失"}</p>
    </article>
  );
}
