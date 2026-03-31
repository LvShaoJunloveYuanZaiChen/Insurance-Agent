# Skills 使用指南

## 1. 什么是 Skills（给初学者）

Skill 可以理解成“可复用的工程操作手册 + 资源集合”。

作用：
- 把反复出现的维护流程标准化
- 降低新人上手成本
- 减少遗漏（比如改了规则但没改测试）

## 2. 本项目内置 Skills

1. `backend-rules-skill`
- 负责规则 YAML / advice / 规则测试维护

2. `frontend-report-skill`
- 负责报告页与组件维护、前后端类型对齐

3. `eval-harness-skill`
- 负责 harness 回归运行、case 配置和差异分析

## 3. 入口文件

- 项目级索引：`AGENTS.md`
- 各 skill 入口：`skills/<skill-name>/SKILL.md`

## 4. 推荐使用方式

1. 先在 `AGENTS.md` 看有哪些 skill
2. 进入目标 skill 的 `SKILL.md`
3. 按里面的操作顺序执行
4. 用对应 checklist 做收尾检查

## 5. 当前实现状态

- 结构和文档已落地，可直接用于工程协作。
- 尚未接入外部 skill 市场或远程分发，这是后续可选项。
