"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";

import type { ReportOutput } from "@/types/report";

type ReportStateContextValue = {
  caseId: string | null;
  report: ReportOutput | null;
  setReportData: (caseId: string, report: ReportOutput) => void;
  clearReport: () => void;
};

const STORAGE_KEY = "insurance-agent-report-v1";

const ReportStateContext = createContext<ReportStateContextValue | null>(null);

export function ReportStateProvider({ children }: { children: React.ReactNode }) {
  const [caseId, setCaseId] = useState<string | null>(null);
  const [report, setReport] = useState<ReportOutput | null>(null);

  useEffect(() => {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return;
    }
    try {
      const parsed = JSON.parse(raw) as { caseId: string; report: ReportOutput };
      setCaseId(parsed.caseId);
      setReport(parsed.report);
    } catch {
      window.localStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  const value = useMemo<ReportStateContextValue>(
    () => ({
      caseId,
      report,
      setReportData: (nextCaseId, nextReport) => {
        setCaseId(nextCaseId);
        setReport(nextReport);
        window.localStorage.setItem(
          STORAGE_KEY,
          JSON.stringify({ caseId: nextCaseId, report: nextReport })
        );
      },
      clearReport: () => {
        setCaseId(null);
        setReport(null);
        window.localStorage.removeItem(STORAGE_KEY);
      },
    }),
    [caseId, report]
  );

  return <ReportStateContext.Provider value={value}>{children}</ReportStateContext.Provider>;
}

export function useReportState() {
  const ctx = useContext(ReportStateContext);
  if (!ctx) {
    throw new Error("useReportState must be used inside ReportStateProvider");
  }
  return ctx;
}
