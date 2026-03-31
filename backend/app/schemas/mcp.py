from __future__ import annotations

from pydantic import BaseModel, Field


class McpToolCallRequest(BaseModel):
    """MCP 工具调用请求结构。"""

    tool_name: str = Field(..., description="工具名称，例如 run_policy_review")
    args: dict = Field(default_factory=dict, description="工具参数")


class McpToolCallResponse(BaseModel):
    """MCP 工具调用响应结构。"""

    ok: bool
    tool_name: str
    data: dict = Field(default_factory=dict)
    error: str | None = None


class McpToolDescriptor(BaseModel):
    """工具元数据，用于客户端发现工具能力。"""

    name: str
    description: str
    input_schema: dict = Field(default_factory=dict)
