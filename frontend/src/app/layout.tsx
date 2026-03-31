import type { Metadata } from "next";
import "./globals.css";
import { AppNav } from "@/components/app-nav";
import { ReportStateProvider } from "@/components/report-state-provider";

export const metadata: Metadata = {
  title: "保险验单智能体 MVP",
  description: "基于 LangGraph 的保险验单工作流系统（前端报告阶段）",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>
        <ReportStateProvider>
          <AppNav />
          <main className="px-6 py-8">{children}</main>
        </ReportStateProvider>
      </body>
    </html>
  );
}
