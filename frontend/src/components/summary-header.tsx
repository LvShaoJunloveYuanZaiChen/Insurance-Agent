export function SummaryHeader({
  title,
  subtitle,
  headline,
}: {
  title: string;
  subtitle: string;
  headline: string;
}) {
  return (
    <section className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
      <p className="text-sm text-slate-500">{subtitle}</p>
      <h1 className="mt-2 text-2xl font-bold text-slate-900">{title}</h1>
      <p className="mt-3 rounded-lg bg-sky-50 p-3 text-sm text-sky-900">{headline}</p>
    </section>
  );
}
