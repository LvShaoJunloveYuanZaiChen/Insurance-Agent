# 保险验单智能体（阶段 9：真实能力增强 + MCP + Skills + Harness）

本项目是一个基于 **LangGraph** 的保险验单 agent。

当前阶段目标：在保持 MVP 可演示能力的基础上，进一步引入“真实 provider 接入结构、MCP 工具化接口、Skills 工程复用、Harness 回归评测”。

---

## 1. 当前能力边界（先看这个）

### 已真实可跑
1. mock mode 全链路（稳定演示与回归基线）
2. real mode 最小闭环（文本解析 -> 抽取 -> 规则 -> 报告）
3. execution 持久化（SQLite）
4. review request / submit / resume 闭环
5. MCP HTTP 工具接口（`/api/mcp/tools` + `/api/mcp/tools/call`）
6. Harness 回归器（`python harness/runner.py`）

### 可配置接入（已留接口）
1. OpenAI-compatible LLM provider（参数化 endpoint/model/api_key）
2. OCR provider 抽象与 registry
3. stdio MCP server（需安装 MCP SDK）

### 当前仍为 stub / TODO
1. 真实 OCR provider（默认 stub）
2. 真实外部 LLM 调用（OpenAI-compatible provider 当前为骨架）

---

## 2. 技术栈

- 后端：Python 3.11、FastAPI、Pydantic、LangGraph、PyYAML
- 前端：Next.js、TypeScript、Tailwind
- 规则：YAML（`config/rules`）
- 持久化：SQLite（execution store）
- 评测：pytest + harness

---

## 3. 从零启动（初学者一步一步）

### 步骤 1：准备环境
1. 安装 Python 3.11
2. 安装 Node.js（建议 20+）

### 步骤 2：配置环境变量
1. 复制 `.env.example` 为 `.env`
2. 至少确认：
   - `INS_AGENT_API_PREFIX`
   - `INS_AGENT_LLM_PROVIDER`
   - `INS_AGENT_PERSISTENCE_DB_PATH`
   - `NEXT_PUBLIC_API_BASE_URL`

### 步骤 3：启动后端
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 步骤 4：启动前端
```bash
cd frontend
npm install
npm run dev
```

### 步骤 5：访问页面
- 首页：`http://localhost:3000`
- 上传页：`http://localhost:3000/upload`

---

## 4. mock mode / real mode / MCP mode 怎么跑

### A. mock mode（推荐先跑）
```bash
curl -X POST "http://localhost:8000/api/run-full-graph?mode=mock" \
  -H "Content-Type: application/json" \
  -d @../fixtures/mock_cases/wealth_case.json
```

### B. real mode（最小闭环）
```bash
curl -X POST "http://localhost:8000/api/run-full-graph?mode=real" \
  -H "Content-Type: application/json" \
  -d @../fixtures/mock_cases/wealth_case.json
```

### C. MCP HTTP 工具模式
```bash
curl "http://localhost:8000/api/mcp/tools"

curl -X POST "http://localhost:8000/api/mcp/tools/call" \
  -H "Content-Type: application/json" \
  -d '{"tool_name":"list_demo_cases","args":{}}'
```

### D. stdio MCP server（可选）
```bash
cd backend
pip install mcp
python -m app.mcp.server
```

---

## 5. 关键 API

- `POST /api/run-full-graph?mode=mock|real`
- `POST /api/generate-report`
- `GET /api/demo-cases`
- `POST /api/run-demo-case`
- `GET /api/executions/{execution_id}`
- `GET /api/executions`
- `POST /api/review/request`
- `POST /api/review/submit`
- `POST /api/review/resume`
- `GET /api/mcp/tools`
- `POST /api/mcp/tools/call`

---

## 6. 测试与评测

### pytest
```bash
cd backend
python -m pytest -q
```

### Harness 回归
```bash
python harness/runner.py
```

输出：
- 终端摘要
- `harness/output/latest_result.json`

---

## 7. Skills 怎么用

项目内置 skills 目录：
- `skills/backend-rules-skill`
- `skills/frontend-report-skill`
- `skills/eval-harness-skill`

入口索引见：`AGENTS.md`

---

## 8. 合规说明

- 本工具为消费者自查工具，不构成法律、理赔、投资建议。
- 风险结论由规则引擎输出，不由 LLM 直接生成。
- 最终以保险合同、核保记录和保险公司审核为准。

---

## 9. 深入文档

- `docs/mcp_integration.md`
- `docs/skills_guide.md`
- `docs/harness_guide.md`
- `docs/project_bootstrap_guide.md`
- `docs/real_mode_runbook.md`
- `docs/stage7_stage8_reconciliation.md`

---

## 10. 下一阶段建议

1. 接入真实 OCR provider（保留页级位置信息和置信度）
2. 接入真实 OpenAI/兼容 API 字段抽取
3. 增加 review 工作台和审计日志
4. 将 harness 结果接入 CI 阈值门禁
