# backend-rules-skill

## 这个 skill 是做什么的

用于维护后端规则体系，尤其是：
- 新增规则
- 修改规则命中逻辑
- 调整 advice 映射
- 补齐规则回归测试

## 什么时候触发

当需求涉及：
- `config/rules/*.yaml`
- `config/advice/templates.yaml`
- `backend/tests/test_rule_engine.py`
- `backend/tests/test_rule_loader.py`

## 推荐操作顺序

1. 先读现有规则和命中测试。
2. 再改 YAML（不要改成硬编码 if-else）。
3. 再更新 advice 模板。
4. 最后补测试和 README 规则清单。

## 关键资源

- `resources/rules_checklist.md`
