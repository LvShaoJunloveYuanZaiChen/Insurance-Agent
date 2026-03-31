"use client";

import Link from "next/link";

export function EmptyReportState() {
  return (
    <section className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
      <h2 className="text-xl font-bold">暂无可展示的验单报告</h2>
      <p className="mt-2 text-sm text-slate-700">
        请先在上传页提交材料并完成分析，再返回查看各页面内容。
      </p>
      <Link
        href="/upload"
        className="mt-4 inline-block rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white"
      >
        前往上传页
      </Link>
    </section>
  );
}
