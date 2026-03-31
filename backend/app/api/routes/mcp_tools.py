"""MCP 路由（HTTP 适配层）。

说明：
- 这是为了让项目在没有额外 MCP SDK 依赖时，也能先以 HTTP 方式暴露同等工具能力。
- 真正的 stdio MCP server 在 `app/mcp/server.py` 中可选启用。
"""

from __future__ import annotations

from fastapi import APIRouter

from app.mcp.toolkit import mcp_toolkit
from app.schemas.mcp import McpToolCallRequest, McpToolCallResponse, McpToolDescriptor

router = APIRouter(prefix="/mcp", tags=["mcp"])


@router.get("/tools", response_model=list[McpToolDescriptor])
def list_mcp_tools() -> list[McpToolDescriptor]:
    """列出可用 MCP 工具。"""

    return [McpToolDescriptor.model_validate(item) for item in mcp_toolkit.describe_tools()]


@router.post("/tools/call", response_model=McpToolCallResponse)
def call_mcp_tool(payload: McpToolCallRequest) -> McpToolCallResponse:
    """统一 MCP 工具调用入口。"""

    try:
        if payload.tool_name == "run_policy_review":
            data = mcp_toolkit.run_policy_review(
                payload=payload.args.get("payload", {}),
                mode=payload.args.get("mode", "mock"),
            )
        elif payload.tool_name == "get_execution_status":
            data = mcp_toolkit.get_execution_status(execution_id=payload.args.get("execution_id", ""))
        elif payload.tool_name == "list_demo_cases":
            data = mcp_toolkit.list_demo_cases()
        elif payload.tool_name == "resume_review_case":
            data = mcp_toolkit.resume_review_case(execution_id=payload.args.get("execution_id", ""))
        elif payload.tool_name == "fetch_report_evidence":
            data = mcp_toolkit.fetch_report_evidence(execution_id=payload.args.get("execution_id", ""))
        else:
            return McpToolCallResponse(ok=False, tool_name=payload.tool_name, error=f"unknown_tool:{payload.tool_name}")

        return McpToolCallResponse(ok=True, tool_name=payload.tool_name, data=data)
    except Exception as exc:  # noqa: BLE001
        return McpToolCallResponse(ok=False, tool_name=payload.tool_name, error=str(exc))
