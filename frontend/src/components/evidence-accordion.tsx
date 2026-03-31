"use client";

import { useState } from "react";

import type { EvidenceIndexItem } from "@/types/report";

export function EvidenceAccordion({ groups }: { groups: Array<{ ruleId: string; items: EvidenceIndexItem[] }> }) {
  const [openRuleId, setOpenRuleId] = useState<string | null>(groups[0]?.ruleId ?? null);

  return (
    <div className="space-y-3">
      {groups.map((group) => {
        const open = openRuleId === group.ruleId;
        return (
          <article key={group.ruleId} className="rounded-xl border border-slate-200 bg-white shadow-sm">
            <button
              type="button"
              className="flex w-full items-center justify-between px-4 py-3 text-left"
              onClick={() => setOpenRuleId(open ? null : group.ruleId)}
            >
              <span className="font-semibold">规则 {group.ruleId}</span>
              <span className="text-xs text-slate-500">{open ? "收起" : "展开"}</span>
            </button>
            {open && (
              <div className="space-y-3 border-t border-slate-200 px-4 py-3">
                {group.items.map((item, idx) => (
                  <div key={`${item.rule_id}-${item.evidence_field}-${idx}`} className="rounded-md bg-slate-50 p-3">
                    <p className="text-sm font-semibold">字段：{item.evidence_field}</p>
                    {item.doc_name && (
                      <p className="mt-1 text-xs text-slate-600">
                        文档：{item.doc_name} {item.page ? `第${item.page}页` : ""}
                      </p>
                    )}
                    {item.snippet && <p className="mt-1 text-sm text-slate-700">证据片段：{item.snippet}</p>}
                    {item.formula && (
                      <div className="mt-2 rounded-md border border-slate-200 bg-white p-2 text-xs text-slate-700">
                        <p>派生公式：{item.formula}</p>
                        <p className="mt-1">输入字段：{item.inputs.join("、") || "无"}</p>
                        <p className="mt-1">解释：{item.derived_explanation ?? "无"}</p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}
