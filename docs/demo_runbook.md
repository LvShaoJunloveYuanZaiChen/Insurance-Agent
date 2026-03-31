# Demo Runbook（MVP 阶段演示手册）

## 1. 演示目标

用 10-15 分钟完成一次端到端演示，展示：
- 输入 -> 分类 -> 抽取 -> 标准化 -> 规则 -> 报告
- 不同险种样本触发不同风险
- 前端 8 个功能区具备可读性和可追溯证据

## 2. 演示前准备

1. 启动后端：`uvicorn app.main:app --reload --port 8000`
2. 启动前端：`npm run dev`
3. 打开前端 `/upload`
4. 确认选择“演示样本模式”

## 3. 推荐演示顺序

1. 先跑 `wealth`（理财险）：
   - 重点看：退保损失、收益演示风险、存款化销售
2. 再跑 `auto`（车险）：
   - 重点看：三者险保额不足、医保外用药缺失、全险误导
3. 再跑 `million_medical`（百万医疗）：
   - 重点看：非保证续保、外购药/特药责任缺失
4. 补充 `critical_illness` / `term_life` / `accident` 说明跨险种能力

## 4. 每个样本重点展示点

- `million_medical`
  - 代表规则：`R0_RENEWAL_NOT_GUARANTEED`, `R0_MEDICAL_EXTERNAL_DRUG_MISSING`
  - 页面重点：材料识别页 + 通用体检页
- `critical_illness`
  - 代表规则：`R0_CI_MILD_MODERATE_WEAK`, `R0_CI_HIGH_FREQ_COVERAGE_WEAK`
  - 页面重点：险种专项页（重疾模块）
- `accident`
  - 代表规则：`R0_HIGH_RISK_ACTIVITY_EXCLUSION`
  - 页面重点：通用体检页 + 证据页
- `term_life`
  - 代表规则：`R0_TERM_LIFE_PERIOD_MISMATCH`, `R0_DISCLOSURE_WEAKENED_BY_SALES`
  - 页面重点：险种专项页 + 销售误导页
- `wealth`
  - 代表规则：`R0_SURRENDER_LOSS_HIGH_5Y`, `R0_WEALTH_DEPOSIT_PITCH`
  - 页面重点：报告首页 + 建议动作页
- `auto`
  - 代表规则：`R0_AUTO_TPL_LOW_LIMIT`, `R0_AUTO_ALL_RISK_MISLEADING`
  - 页面重点：销售误导页 + 证据页

## 5. 前端操作路径

1. 上传页：选择样本并一键分析
2. 材料识别页：看材料完整度和缺失提示
3. 报告首页：看五维风险 + Top3 风险 + 建议摘要
4. 通用体检页：看用户可读栏目（保什么/不保什么等）
5. 险种专项页：看按险种模块聚合结果
6. 销售误导页：看误导类型、证据、建议
7. 建议动作页：看按紧急程度分组的动作清单
8. 证据页：展开查看 rule_id 对应 evidence / formula / inputs

## 6. 后端代表性输出观察点

- `report.rule_execution_summary`
  - `hit_count`, `insufficient_data_count`, `high_risk_hit_count`
- `report.aggregations`
  - `risk_dimensions`, `top_risks`, `recommended_actions`
- `report.report_views`
  - `executive_summary`, `mis_selling_review`, `evidence_index`

## 7. 演示话术建议（避免过度结论）

- 推荐说法：
  - “系统识别到**存在风险**，建议进一步核实。”
  - “结论基于当前材料，缺失材料会影响判断完整性。”
- 避免说法：
  - “这份合同一定有问题。”
  - “保险公司一定拒赔。”

## 8. 常见问题排查

- 若前端无结果：确认后端地址 `NEXT_PUBLIC_API_BASE_URL`
- 若规则命中异常：检查对应 fixture 文本关键字是否被修改
- 若出现 insufficient_data：先去“材料识别页”查看缺失项提示
