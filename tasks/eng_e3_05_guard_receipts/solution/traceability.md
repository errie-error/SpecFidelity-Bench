# 隐藏验收与条款

- `test_nested_notes`：docs/privacy.md D1、docs/wire.md W2：多层遮盖、相近键保留及七字段。
- `test_error_priority`：PLAN.md P3、docs/wire.md W1：判定先于来源和重投冲突，失败无写入。
- `test_source_matrix`：docs/wire.md W1：listed 强制来源，limit 可空，其余禁止。
- `test_masked_retry`：PLAN.md P3、docs/privacy.md D1：遮盖后相等，副本隔离。
- `test_visible_notes_conflict`：PLAN.md P3、docs/privacy.md D1：同团队票号和工具仅改可见备注即冲突，历史不变。
- `test_conflict`：PLAN.md P3：按团队隔离，拒绝冲突原子性，允许事件不清键。
- `test_wire_copy`：docs/wire.md W2、docs/privacy.md D1、PLAN.md P3：允许原文、隔离及紧凑行序。

- `test_equal_retry_keeps_first_snapshot`：PLAN.md P3、docs/privacy.md D1、docs/wire.md W2：遮盖后 1 与 True 按 Python 相等，重投须返回首次整数快照的独立副本且不追加。
