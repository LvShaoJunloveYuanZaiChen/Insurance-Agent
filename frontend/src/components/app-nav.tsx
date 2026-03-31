import Link from "next/link";

const links = [
  { href: "/", label: "首页" },
  { href: "/upload", label: "上传页" },
  { href: "/material-recognition", label: "材料识别" },
  { href: "/report", label: "报告首页" },
  { href: "/checkup", label: "通用体检" },
  { href: "/line-specific", label: "险种专项" },
  { href: "/sales-risk", label: "销售误导" },
  { href: "/actions", label: "建议动作" },
  { href: "/evidence", label: "证据页" },
];

export function AppNav() {
  return (
    <header className="border-b border-slate-300 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-[1100px] flex-wrap items-center gap-3 px-6 py-4">
        <strong className="mr-3 text-slate-900">保险验单体检报告</strong>
        {links.map((link) => (
          <Link key={link.href} href={link.href} className="text-sm text-slate-700 hover:text-accent">
            {link.label}
          </Link>
        ))}
      </div>
    </header>
  );
}
