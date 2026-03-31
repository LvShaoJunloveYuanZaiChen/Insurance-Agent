# Real Mode Runbook

## 1. 目标

验证 real mode 最小闭环：
文档输入 -> 解析 -> 抽取 -> 标准化 -> 规则 -> 报告，并可通过 review 接口恢复执行。

## 2. 启动

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## 3. 直接运行 real mode

```bash
curl -X POST "http://localhost:8000/api/run-full-graph?mode=real" \
  -H "Content-Type: application/json" \
  -d @../fixtures/mock_cases/wealth_case.json
```

返回重点字段：
- `status`
- `execution_id`
- `thread_id`
- `extraction_mode`

## 4. 查看执行快照

```bash
curl "http://localhost:8000/api/executions/<execution_id>"
```

## 5. 触发并完成 review 流程（示例）

```bash
curl -X POST "http://localhost:8000/api/review/request" \
  -H "Content-Type: application/json" \
  -d '{"execution_id":"<execution_id>","reason":"manual_check_required","requested_by":"qa"}'

curl -X POST "http://localhost:8000/api/review/submit" \
  -H "Content-Type: application/json" \
  -d '{"execution_id":"<execution_id>","reviewer":"qa","decision":"approved","notes":"ok"}'

curl -X POST "http://localhost:8000/api/review/resume" \
  -H "Content-Type: application/json" \
  -d '{"execution_id":"<execution_id>"}'
```

## 6. 已知限制

- image OCR 目前为 stub（会给 warning，不会伪造高精度识别）。
- openai-compatible provider 目前为 stub（会给 warning）。
- real mode 当前最稳定输入是 `content_text` 已存在的文档。

## 7. 调试建议

- 若 status 为 `human_review_required`，先走 review submit + resume。
- 若 provider warning 较多，先切回 `mode=mock` 验证规则/报告链路。
