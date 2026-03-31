"""MCP Toolkit：把后端核心能力封装成可复用工具函数。

设计目标：
1. MCP server、FastAPI route、未来 Agents SDK 都可以复用同一套工具实现。
2. 避免在 MCP 层重复写一套业务逻辑。
3. 所有工具都围绕“可序列化输入/输出”，便于跨进程或跨客户端调用。
"""

from __future__ import annotations

from typing import Any

from app.graph.runner import graph_runner
from app.schemas.case import CaseCreateRequest
from app.schemas.document import ExtractionMode
from app.services.demo_case_service import demo_case_service
from app.services.execution_store import execution_store


class PolicyReviewMcpToolkit:
    """保险验单 MCP 工具集合。"""

    def run_policy_review(self, *, payload: dict[str, Any], mode: str = "mock") -> dict[str, Any]:
        """运行完整验单流程。

        输入：
        - payload: 与 CaseCreateRequest 对齐的数据结构。
        - mode: mock 或 real。

        输出：
        - execution_id/thread_id/status/report 等核心结果。
        """

        case_payload = CaseCreateRequest.model_validate(payload)
        extraction_mode = ExtractionMode(mode)
        result = graph_runner.run_case(case_payload, extraction_mode=extraction_mode)
        return {
            "case_id": result.get("case_id"),
            "execution_id": result.get("execution_id"),
            "thread_id": result.get("thread_id"),
            "status": result.get("status"),
            "report": result.get("final_output") or {},
        }

    def get_execution_status(self, *, execution_id: str) -> dict[str, Any]:
        """查询执行状态。"""

        snapshot = execution_store.get(execution_id)
        if snapshot is None:
            return {"found": False, "execution_id": execution_id}
        return {
            "found": True,
            "execution_id": snapshot["execution_id"],
            "thread_id": snapshot["thread_id"],
            "case_id": snapshot["case_id"],
            "mode": snapshot["mode"],
            "status": snapshot["status"],
            "updated_at": snapshot["updated_at"],
        }

    def list_demo_cases(self) -> dict[str, Any]:
        """列出演示样本。"""

        items = [demo_case_service.to_dict(item) for item in demo_case_service.list_cases()]
        return {"items": items}

    def resume_review_case(self, *, execution_id: str) -> dict[str, Any]:
        """恢复人工复核后的执行。"""

        try:
            result = graph_runner.resume_execution(execution_id)
        except KeyError:
            return {"ok": False, "error": f"execution_not_found:{execution_id}"}

        return {
            "ok": True,
            "execution_id": result.get("execution_id"),
            "status": result.get("status"),
            "report": result.get("final_output") or {},
        }

    def fetch_report_evidence(self, *, execution_id: str) -> dict[str, Any]:
        """获取报告证据索引，用于外部 agent 做 drilldown。"""

        snapshot = execution_store.get(execution_id)
        if snapshot is None:
            return {"found": False, "execution_id": execution_id, "evidence_index": []}

        state = snapshot["state"]
        report = state.get("final_output") or state.get("report_payload") or {}
        evidence = (report.get("report_views") or {}).get("evidence_index") or []
        return {
            "found": True,
            "execution_id": execution_id,
            "evidence_index": evidence,
        }

    def describe_tools(self) -> list[dict[str, Any]]:
        """返回工具描述清单，供 MCP 客户端发现能力。"""

        return [
            {
                "name": "run_policy_review",
                "description": "运行保险验单完整流程，返回执行状态与报告。",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "payload": {"type": "object"},
                        "mode": {"type": "string", "enum": ["mock", "real"]},
                    },
                    "required": ["payload"],
                },
            },
            {
                "name": "get_execution_status",
                "description": "根据 execution_id 查询执行状态。",
                "input_schema": {
                    "type": "object",
                    "properties": {"execution_id": {"type": "string"}},
                    "required": ["execution_id"],
                },
            },
            {
                "name": "list_demo_cases",
                "description": "获取演示样本列表。",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "resume_review_case",
                "description": "恢复处于 review 流程的执行。",
                "input_schema": {
                    "type": "object",
                    "properties": {"execution_id": {"type": "string"}},
                    "required": ["execution_id"],
                },
            },
            {
                "name": "fetch_report_evidence",
                "description": "提取指定执行对应报告的证据索引。",
                "input_schema": {
                    "type": "object",
                    "properties": {"execution_id": {"type": "string"}},
                    "required": ["execution_id"],
                },
            },
        ]


mcp_toolkit = PolicyReviewMcpToolkit()
