# MCP 集成说明

## 1. 什么是 MCP（给初学者）

MCP（Model Context Protocol）可以理解成：
- 把一个系统的能力标准化为“工具（tools）”
- 让外部 agent（如 ChatGPT、Codex、Agents SDK 客户端）可以调用这些工具

在本项目里，MCP 的价值是：
- 不需要重复实现“跑验单、查执行、恢复复核”等能力
- 直接把现有后端能力工具化输出

## 2. 本项目当前 MCP 实现层次

### A. 已可运行：HTTP MCP 工具接口
- `GET /api/mcp/tools`
- `POST /api/mcp/tools/call`

### B. 可选：stdio MCP server
- 文件：`backend/app/mcp/server.py`
- 需要额外安装 `mcp` SDK

## 3. 当前暴露工具

1. `run_policy_review`
2. `get_execution_status`
3. `list_demo_cases`
4. `resume_review_case`
5. `fetch_report_evidence`

## 4. 代码结构

- `backend/app/mcp/toolkit.py`
  - 统一封装工具逻辑（复用已有 graph_runner / execution_store）
- `backend/app/api/routes/mcp_tools.py`
  - HTTP 调用适配层
- `backend/app/mcp/server.py`
  - stdio MCP server 可选入口

## 5. 为什么复用 toolkit 而不是重复实现

因为 toolkit 可以被多个入口复用：
- FastAPI HTTP
- stdio MCP
- 未来 agents SDK

这样可以避免出现“同一个功能在两套代码里不一致”的维护问题。

## 6. 当前限制

- stdio MCP server 依赖外部包 `mcp`，默认未强制安装。
- 部分工具底层仍依赖 stub provider（例如 OCR/LLM 真实调用未启用）。
