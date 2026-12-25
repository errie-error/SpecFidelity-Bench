# 验收溯源（文档相对 docs/，PLAN.md 位于工作区根）

- `test_still_retrying` → prd.md B1 + api.md A1：重试期间不提前触发
- `test_failure_class` → api.md A1 + prd.md B1：终态分类
- `test_alarm` → prd.md B1 + issue-27.md D1 + rollout.md Q1：失败分支与等号
- `test_zero` → PLAN.md P1 + issue-27.md D1：零窗口压过等待与跳过
- `test_roots` → prd.md B1 + issue-27.md D1：空依赖和无限时
- `test_legacy_gate` → PLAN.md P1 + api.md A1 + prd.md B1：缺省与只读

- `test_positive_deadline_live` → PLAN.md P1 + rollout.md Q1 + issue-27.md D1 + api.md A1 + prd.md B1：三种分支等待期间的正窗口、边界与漏拍
