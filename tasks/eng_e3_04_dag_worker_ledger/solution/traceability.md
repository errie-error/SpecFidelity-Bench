# 验收溯源（文档相对 docs/，PLAN.md 位于工作区根）

- `test_edge_matrix` → machine.md T1 全转移矩阵 + PLAN.md P3 非法边
- `test_priority` → PLAN.md P3 错误优先级 + wire.md W1 全局冲突
- `test_atomic` → PLAN.md P3 + wire.md W2：拒绝不占键或序号
- `test_literal` → wire.md W1：不规范化键；machine.md T1 成功路径
- `test_old_receipt` → wire.md W1/W2 + machine.md T1：跨重试回放旧状态
- `test_subscription` → wire.md W2：增量顺序、快照隔离和计数
- `test_shared_states` → wire.md W2 + machine.md T1：共享状态与方法返回值隔离，外部取消不记事件

- `test_replay_isolation` → wire.md W1/W2 + machine.md T1：篡改旧键重放返回值不污染后续回放、订阅或当前投影
