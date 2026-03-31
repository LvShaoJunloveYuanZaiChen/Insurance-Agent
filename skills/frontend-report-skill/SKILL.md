# frontend-report-skill

## 这个 skill 是做什么的

用于维护前端报告页和展示逻辑，确保：
- 类型与后端 schema 对齐
- 视图优先消费 report_views / aggregations
- 中文文案一致

## 什么时候触发

当需求涉及：
- `frontend/src/app/*`
- `frontend/src/components/*`
- `frontend/src/types/report.ts`
- `frontend/src/lib/report-utils.ts`

## 推荐操作顺序

1. 先核对后端 `ReportOutput` 结构。
2. 再改前端 types。
3. 再改组件和页面。
4. 最后检查 loading/error/empty 三态。

## 关键资源

- `resources/report_ui_checklist.md`
