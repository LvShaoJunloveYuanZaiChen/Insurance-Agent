import Link from "next/link";

const cards = [
  { title: "上传页", href: "/upload", desc: "上传材料并启动完整验单流程" },
  { title: "材料识别页", href: "/material-recognition", desc: "查看识别出的材料类型与完整度" },
  { title: "报告首页", href: "/report", desc: "查看体检总览、五维风险与重点问题" },
  { title: "通用体检页", href: "/checkup", desc: "查看保障、理赔、适配性等通用核验结论" },
  { title: "险种专项页", href: "/line-specific", desc: "按险种展示专项风险与建议" },
  { title: "销售误导页", href: "/sales-risk", desc: "查看误导话术风险与证据" },
  { title: "建议动作页", href: "/actions", desc: "按优先级展示可执行动作" },
  { title: "证据页", href: "/evidence", desc: "按规则查看证据与派生公式" },
];

export default function HomePage() {
  return (
    <section className="space-y-6">
      <header className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
        <h1 className="text-3xl font-bold">保险验单智能体</h1>
        <p className="mt-2 text-slate-700">
          当前版本已支持从上传到报告的完整前后端流程，可在页面中查看结构化验单结果。
        </p>
      </header>
      <div className="grid gap-4 md:grid-cols-2">
        {cards.map((card) => (
          <Link
            key={card.href}
            href={card.href}
            className="rounded-xl border border-slate-300 bg-white p-4 shadow-sm hover:border-accent"
          >
            <h2 className="text-lg font-semibold">{card.title}</h2>
            <p className="mt-2 text-sm text-slate-600">{card.desc}</p>
          </Link>
        ))}
      </div>
    </section>
  );
}
