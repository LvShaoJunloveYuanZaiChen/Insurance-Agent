# AGENTS 指南（项目级）

本文件用于告诉后续 AI Agent / Codex：
- 本项目有哪些可复用 skills
- 每个 skill 适合处理什么任务
- 使用 skill 前后要注意什么

## Skills 索引

1. `skills/backend-rules-skill`
- 适用场景：新增/修改 YAML 规则、调整 advice 映射、补规则测试。

2. `skills/frontend-report-skill`
- 适用场景：维护报告页、组件、前端类型与后端 schema 对齐。

3. `skills/eval-harness-skill`
- 适用场景：运行 harness 回归、添加回归 case、分析回归差异。

## 通用约束

- 风险判断只能由 rule engine 完成，LLM 只做字段抽取。
- 不允许删除 mock mode，它是教学和回归基线。
- 新增规则必须同步更新 tests 与文档。
- real mode 如果依赖外部 provider 未配置，必须清晰返回 warning，不可伪造成功。
