# 验收条款映射

- `test_near_ties` → docs/order.md O1–O2 + PLAN.md P2：同桶按片号、保留原对象

- `test_rounded_global_cutoff` → docs/order.md O1–O2 + PLAN.md P2：跨文档按六位舍入分再按 ID 排序，截断不得使用原分

- `test_global_order` → docs/order.md O1 + PLAN.md P2：先折叠再截断，原串排序

- `test_limit_first` → PLAN.md P1 + docs/errors.md E1：消费前校验

- `test_zero_validation` → PLAN.md P1 + docs/errors.md E2：零容量、首错位置与优先级

- `test_field_errors` → docs/errors.md E2 + PLAN.md P1：错误类别、非法分值、满页仍验

- `test_service_page` → PLAN.md P2 + docs/order.md O1：检索保留片段信息并按文档分页

- `test_score_type_identity` → docs/errors.md E2–E3：状态枚举虽与整数等值也不能作为检索分数。
- `test_builtin_fields_and_large_scores` → docs/errors.md E1–E3 + docs/order.md O1 + PLAN.md P2：逐字段排除子类，超大内建整数可排序且对象不变。
