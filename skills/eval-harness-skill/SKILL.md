# eval-harness-skill

## 这个 skill 是做什么的

用于运行和维护回归评测 Harness，尤其是：
- 新增 case-driven 回归用例
- 分析规则命中差异
- 分析报告关键字段缺失
- 复核 review/resume 闭环是否退化

## 什么时候触发

当需求涉及：
- `harness/regression_cases.yaml`
- `harness/runner.py`
- `backend/tests/test_run_full_graph_api.py`

## 推荐操作顺序

1. 先跑 `python harness/runner.py` 看基线。
2. 新增或调整回归 case。
3. 如果失败，定位是规则变化还是抽取变化。
4. 同步更新测试和文档。

## 关键资源

- `resources/harness_checklist.md`
