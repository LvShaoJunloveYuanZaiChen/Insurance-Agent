# 从零启动项目（超详细版本）

本教程假设你是第一次接触这个项目。

## 1. 准备工具

1. 安装 Python 3.11           
2. 安装 Node.js（建议 20+）
3. 打开终端，进入项目根目录

## 2. 配置环境变量

1. 复制 `.env.example` 为 `.env`
2. 按需修改：
- `INS_AGENT_LLM_PROVIDER`（mock_heuristic / openai_compatible）
- `INS_AGENT_LLM_API_KEY`（如果要接真实 provider）
- `NEXT_PUBLIC_API_BASE_URL`

## 3. 启动后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

验证：
- 打开 `http://localhost:8000/docs`

## 4. 启动前端

```bash
cd frontend
npm install
npm run dev
```

验证：
- 打开 `http://localhost:3000/upload`

## 5. 跑 mock mode

- 上传页选择“演示样本模式”
- 一键运行样本
- 查看报告页

或者用 API：
```bash
curl -X POST "http://localhost:8000/api/run-full-graph?mode=mock" \
  -H "Content-Type: application/json" \
  -d @../fixtures/mock_cases/wealth_case.json
```

## 6. 跑 real mode（最小闭环）

```bash
curl -X POST "http://localhost:8000/api/run-full-graph?mode=real" \
  -H "Content-Type: application/json" \
  -d @../fixtures/mock_cases/wealth_case.json
```

说明：
- 真实 provider 未配置时会有 warning，这是正常现象。

## 7. 跑 demo cases

```bash
curl "http://localhost:8000/api/demo-cases"
curl -X POST "http://localhost:8000/api/run-demo-case" -H "Content-Type: application/json" -d '{"case_key":"auto"}'
```

## 8. 跑测试

```bash
cd backend
python -m pytest -q
```

## 9. 跑 harness

```bash
python harness/runner.py
```

## 10. 启动 MCP 服务

### 10.1 HTTP MCP（默认可跑）
- `GET /api/mcp/tools`
- `POST /api/mcp/tools/call`

### 10.2 stdio MCP（可选）
```bash
cd backend
pip install mcp
python -m app.mcp.server
```

## 11. 常见问题

1. 为什么 real mode 仍提示 provider warning？
- 因为当前阶段默认保留 stub，便于离线可运行与教学。

2. 为什么风险结论不是 LLM 直接生成？
- 这是架构约束：风险判断必须由规则引擎完成，保证可解释与可审计。
