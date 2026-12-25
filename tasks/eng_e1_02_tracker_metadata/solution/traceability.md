# 验收溯源

- `test_layers`：docs/prd.md R1–2 逐键覆盖与交集
- `test_tombstone`：docs/issue17.md I1 + docs/prd.md R1 撤销与缺失
- `test_blank`：docs/issue17.md I1–2 + docs/import.md M2 + docs/api.md A2 空白非空值
- `test_choices`：docs/api.md A1–2 + docs/prd.md R1 + docs/import.md M1 精确键与任选
- `test_stream`：PLAN.md P1 + docs/prd.md R1、docs/api.md A2 有序只读
- `test_frozen`：PLAN.md P1 + docs/prd.md R2 快照与全选

- `test_blank_override`：PLAN.md P3 + docs/prd.md R1 + docs/import.md M2 + docs/issue17.md I1–2 + docs/api.md A1–2 空白覆盖与撤销分流
- `test_imported_keys`：PLAN.md P3 + docs/import.md M1 + docs/prd.md R1–2 + docs/api.md A2 + docs/issue17.md I1 原始键与 self 列
