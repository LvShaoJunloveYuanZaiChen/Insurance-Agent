"""可选 stdio MCP server 启动入口。

使用方式：
1. 安装 MCP SDK（如果未安装，这里会提示并退出）：
   pip install mcp
2. 启动：
   python -m app.mcp.server

说明：
- 这个文件复用 `mcp_toolkit`，不会重复实现业务逻辑。
- 若当前环境没有 MCP SDK，也不影响 FastAPI 主服务运行。
"""

from __future__ import annotations

from app.mcp.toolkit import mcp_toolkit


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(
            "当前环境未安装 MCP SDK，无法启动 stdio MCP server。\n"
            "请先执行: pip install mcp\n"
            f"原始错误: {exc}"
        )

    mcp = FastMCP("insurance-policy-review-agent")

    @mcp.tool()
    def run_policy_review(payload: dict, mode: str = "mock") -> dict:
        return mcp_toolkit.run_policy_review(payload=payload, mode=mode)

    @mcp.tool()
    def get_execution_status(execution_id: str) -> dict:
        return mcp_toolkit.get_execution_status(execution_id=execution_id)

    @mcp.tool()
    def list_demo_cases() -> dict:
        return mcp_toolkit.list_demo_cases()

    @mcp.tool()
    def resume_review_case(execution_id: str) -> dict:
        return mcp_toolkit.resume_review_case(execution_id=execution_id)

    @mcp.tool()
    def fetch_report_evidence(execution_id: str) -> dict:
        return mcp_toolkit.fetch_report_evidence(execution_id=execution_id)

    mcp.run()


if __name__ == "__main__":
    main()
