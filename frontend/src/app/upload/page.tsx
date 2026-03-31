"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

import { useReportState } from "@/components/report-state-provider";
import type { DemoCaseMeta } from "@/types/report";
import {
  listDemoCases,
  runDemoCase,
  runFullGraph,
  uploadRealFiles,
} from "@/lib/api-client";
import { useApiAction } from "@/lib/use-api-action";

type RunMode = "demo" | "upload";

function guessMaterialHint(filename: string): string {
  const lower = filename.toLowerCase();
  if (lower.includes("chat") || lower.includes("wechat") || lower.includes("sales")) return "销售沟通记录";
  if (lower.includes("policy") || lower.includes("contract")) return "保单合同";
  if (lower.includes("proposal")) return "投保单";
  if (lower.includes("illustration") || lower.includes("benefit")) return "利益演示/条款摘要";
  return "待识别材料";
}

export default function UploadPage() {
  const router = useRouter();
  const { setReportData } = useReportState();

  const [runMode, setRunMode] = useState<RunMode>("demo");
  const [demoCases, setDemoCases] = useState<DemoCaseMeta[]>([]);
  const [selectedDemoCase, setSelectedDemoCase] = useState<string>("wealth");

  const [files, setFiles] = useState<File[]>([]);
  const [dragActive, setDragActive] = useState(false);
  const [caseId, setCaseId] = useState<string>(`case-${Date.now()}`);

  const loadDemoCasesAction = useApiAction(listDemoCases);
  const runDemoAction = useApiAction(runDemoCase);
  const uploadAction = useApiAction(uploadRealFiles);
  const runAction = useApiAction(runFullGraph);

  useEffect(() => {
    const load = async () => {
      try {
        const items = await loadDemoCasesAction.run();
        setDemoCases(items);
        if (items.length > 0) {
          setSelectedDemoCase(items[0].case_key);
        }
      } catch {
        // error is already captured by useApiAction state.
      }
    };
    void load();
  }, []);

  const materialHints = useMemo(
    () => files.map((file) => ({ name: file.name, hint: guessMaterialHint(file.name) })),
    [files]
  );

  const selectedDemoMeta = useMemo(
    () => demoCases.find((item) => item.case_key === selectedDemoCase) ?? null,
    [demoCases, selectedDemoCase]
  );

  const onSelectFiles = (nextFiles: FileList | null) => {
    if (!nextFiles) return;
    setFiles(Array.from(nextFiles));
  };

  const handleRunDemoCase = async () => {
    if (!selectedDemoCase) {
      runDemoAction.setError("请先选择一个演示样本。");
      return;
    }

    try {
      const result = await runDemoAction.run({ case_key: selectedDemoCase });
      setReportData(result.case_id, {
        ...result.report,
        debug: {
          ...(result.report.debug ?? {}),
          pipeline_status: result.status,
          execution_id: result.execution_id ?? undefined,
        },
      });
      router.push("/report");
    } catch {
      // error is already captured by useApiAction state.
    }
  };

  const handleStartAnalysis = async () => {
    if (files.length === 0) {
      runAction.setError("请先上传至少一个材料文件。");
      return;
    }

    const normalizedCaseId = caseId.trim() || `case-${Date.now()}`;
    if (normalizedCaseId !== caseId) {
      setCaseId(normalizedCaseId);
    }

    try {
      await uploadAction.run(files, { caseId: normalizedCaseId });

      const result = await runAction.run({
        case_id: normalizedCaseId,
        documents: [],
      }, { mode: "real" });

      setReportData(result.case_id, {
        ...result.report,
        debug: {
          ...(result.report.debug ?? {}),
          pipeline_status: result.status,
          execution_id: result.execution_id ?? undefined,
        },
      });
      router.push("/report");
    } catch {
      // error is already captured by useApiAction state.
    }
  };

  return (
    <section className="space-y-6">
      <header className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-bold">上传与演示入口</h1>
        <p className="mt-2 text-sm text-slate-700">
          支持两种模式：真实上传分析、内置演示样本一键分析。演示样本用于稳定演示，真实上传用于联调验证。
        </p>
        <p className="mt-2 text-xs text-amber-700">
          本工具为消费者自查工具，不构成法律、理赔或投资建议。最终以保险合同及保险公司审核为准。
        </p>
      </header>

      <article className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold">模式选择</h2>
        <div className="mt-3 flex gap-3">
          <button
            type="button"
            onClick={() => setRunMode("demo")}
            className={`rounded-md px-4 py-2 text-sm font-semibold ${
              runMode === "demo" ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700"
            }`}
          >
            演示样本模式
          </button>
          <button
            type="button"
            onClick={() => setRunMode("upload")}
            className={`rounded-md px-4 py-2 text-sm font-semibold ${
              runMode === "upload" ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700"
            }`}
          >
            真实上传模式
          </button>
        </div>
      </article>

      {runMode === "demo" ? (
        <article className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Demo Case Launcher</h2>
          <p className="mt-2 text-sm text-slate-700">选择内置样本，一键运行完整 LangGraph 流程。</p>

          <div className="mt-4 flex flex-wrap items-end gap-3">
            <label className="text-sm text-slate-700">
              演示样本
              <select
                value={selectedDemoCase}
                onChange={(e) => setSelectedDemoCase(e.target.value)}
                className="ml-2 rounded border border-slate-300 px-2 py-1 text-sm"
              >
                {demoCases.map((item) => (
                  <option key={item.case_key} value={item.case_key}>
                    {item.title}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              onClick={handleRunDemoCase}
              disabled={runDemoAction.loading || loadDemoCasesAction.loading}
              className="rounded-md bg-slate-900 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
            >
              {runDemoAction.loading ? "分析中..." : "一键运行演示"}
            </button>
          </div>

          {selectedDemoMeta && (
            <div className="mt-4 rounded-lg bg-slate-50 p-4 text-sm text-slate-700">
              <p className="font-semibold">样本说明：{selectedDemoMeta.description}</p>
              <p className="mt-1">预期命中规则：{selectedDemoMeta.expected_rule_ids.join("、")}</p>
            </div>
          )}

          {(loadDemoCasesAction.error || runDemoAction.error) && (
            <p className="mt-3 text-sm text-red-600">{loadDemoCasesAction.error ?? runDemoAction.error}</p>
          )}
        </article>
      ) : (
        <>
          <article
            className={`rounded-2xl border-2 border-dashed bg-white p-6 shadow-sm ${
              dragActive ? "border-accent bg-sky-50" : "border-slate-300"
            }`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              onSelectFiles(e.dataTransfer.files);
            }}
          >
            <p className="text-sm text-slate-700">拖拽文件到此区域，或点击选择文件。</p>
            <label className="mt-4 inline-block cursor-pointer rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white">
              选择文件
              <input
                type="file"
                className="hidden"
                multiple
                onChange={(e) => onSelectFiles(e.target.files)}
              />
            </label>
          </article>

          <article className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-end gap-3">
              <label className="text-sm text-slate-700">
                Case ID
                <input
                  value={caseId}
                  onChange={(e) => setCaseId(e.target.value)}
                  className="ml-2 rounded border border-slate-300 px-2 py-1 text-sm"
                />
              </label>
              <button
                type="button"
                onClick={handleStartAnalysis}
                disabled={runAction.loading || uploadAction.loading}
                className="rounded-md bg-slate-900 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
              >
                {runAction.loading || uploadAction.loading ? "分析中..." : "开始分析"}
              </button>
            </div>
            {(uploadAction.error || runAction.error) && (
              <p className="mt-3 text-sm text-red-600">{uploadAction.error ?? runAction.error}</p>
            )}
          </article>

          <article className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-semibold">已选择材料</h2>
            {materialHints.length === 0 ? (
              <p className="mt-2 text-sm text-slate-600">尚未选择文件。</p>
            ) : (
              <ul className="mt-3 space-y-2">
                {materialHints.map((item) => (
                  <li key={item.name} className="rounded-md bg-slate-50 p-3 text-sm">
                    <p className="font-semibold">{item.name}</p>
                    <p className="mt-1 text-slate-600">材料类型提示：{item.hint}</p>
                  </li>
                ))}
              </ul>
            )}
          </article>
        </>
      )}
    </section>
  );
}
