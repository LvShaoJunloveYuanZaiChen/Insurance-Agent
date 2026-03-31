# Harness 回归指南

## 1. 为什么不仅要 pytest，还要 harness

- pytest 更擅长函数/模块级断言。
- harness 更擅长“端到端业务链路”回归。

本项目 harness 覆盖：
1. 规则命中回归
2. real mode 抽取回归
3. 报告关键字段回归
4. review/resume 回归
5. demo case 端到端回归

## 2. 目录结构

- `harness/regression_cases.yaml`：回归用例配置
- `harness/runner.py`：统一运行入口
- `harness/output/latest_result.json`：结果输出

## 3. 如何运行

```bash
python harness/runner.py
```

## 4. 输出怎么看

终端会输出：
- 总用例数
- 通过/失败数
- 每个 case 的 PASS/FAIL

同时生成 JSON 结果文件，便于 CI 或二次分析。

## 5. 新增 case 的建议

1. 优先覆盖“最容易退化”的链路（real mode + review）。
2. 每个 case 都写 `expected_status`。
3. 关键规则用 `expected_hit_rules`。
4. 关键结构用 `expected_report_fields`。

## 6. 当前限制

- 目前是文本报告，不含可视化。
- provider 为 stub 时，某些语义级回归无法代表真实线上质量。
