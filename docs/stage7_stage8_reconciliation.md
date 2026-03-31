# 阶段 7 对账与补尾记录（阶段 8 最小增量）

## 1. 对账结论

已落地（来自阶段 7 中断前）：
- schema/state/settings 扩展
- real mode 服务骨架
- graph 分支化与 runner 持久化骨架

未完成（已在本轮补齐）：
- `document_pipeline.py` 全量 real-mode/execution/review API
- execution store recent list 能力
- 阶段 7 对应测试集
- README 与 real-mode 运行文档

## 2. 阶段 7 补尾项

1. API 补齐：
- `POST /api/upload-real-documents`
- `POST /api/run-full-graph?mode=mock|real`
- `GET /api/executions/{execution_id}`
- `POST /api/review/request`
- `POST /api/review/submit`
- `POST /api/review/resume`

2. 最小闭环：
- real mode 从 extract 到 finalize 输出贯通
- review pending 时仍返回可消费 report 快照

3. 验证：
- 新增 parser/router/llm/store/integration/review 测试

## 3. 阶段 8 最小新增

1. LLM provider 接口清晰化：
- mock provider
- openai-compatible stub provider
- fallback stub provider

2. execution 列表能力：
- `GET /api/executions`

## 4. 仍是 TODO/stub

- OCR 真实 provider
- OpenAI/兼容模型真实调用
- 分布式持久化与审计级别任务队列
- 人工复核后台 UI
