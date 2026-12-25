# 验收溯源（文档相对 docs/，PLAN.md 位于工作区根）

- `test_switch` → options.md O + PLAN.md P5：标准化与严格开关
- `test_trip` → recovery.md R1 + options.md O + PLAN.md P5：首次失败停机及统计
- `test_reverse` → recovery.md R1/R2 + checkpoint.md J1：逆序筛选与失败后继续
- `test_each_cut` → PLAN.md P5 + checkpoint.md J1/J2：逐拍重启与精确编码
- `test_last_failure` → PLAN.md P5 + options.md O + checkpoint.md J2 + recovery.md R2：同一已注册插件表下图尾 v1 恢复、深拷贝隔离
- `test_transient` → options.md O + recovery.md R1 + checkpoint.md J1：重试成功不补偿
- `test_legacy` → options.md O + checkpoint.md J1/J2：关闭时不调用已注册补偿，保留旧调度与版本防线

- `test_version_type` → PLAN.md P5 + checkpoint.md J2：版本字段必须存在且是严格整数，不能按布尔或浮点数等值兼容

- `test_canonical_undo_error` → PLAN.md P5 + incident.md I1/I2 + checkpoint.md J1/J2 + recovery.md R2：内置 fail 的字典异常串与任意断点后的最终日志逐字节一致

- `test_parent_order_across_restart` → incident.md I2 + options.md O + recovery.md R2 + PLAN.md P5：缓存与成功输出规范化，原始 value 及正向、补偿的 needs 顺序不被重排

- `test_undo_budget_at_startup` → options.md O/O2 + PLAN.md P5：开启时在调度前校验全图独立补偿预算，关闭时忽略
- `test_lost_ack_uses_one_business_key` → receipts.md A1/A2 + checkpoint.md J1 + recovery.md R1：模拟已提交但丢失回执的服务，同节点重发同键、不同节点分离，False 返回确认成功
- `test_mixed_recovery_every_boundary` → PLAN.md P5 + receipts.md A2 + recovery.md R1/R2 + checkpoint.md J1/J2/J3 + incident.md I2：混排旧式超时、多次重发成功和预算耗尽；对比连续、逐拍及选择性重启的完整快照序列、调用顺序与正向报告
- `test_retry_rebuilds_isolated_arguments` → receipts.md A1/A2 + incident.md I2 + recovery.md R2：超时子类、空错误和最新错误透传，重建有序且隔离的结果、父输入和键
- `test_same_message_distinct_terminal_errors` → options.md O2 + receipts.md A2 + checkpoint.md J3：同文案不同异常按类型处理，永久失败恢复后不再重发，零预算不沿用正向重试
- `test_resume_pending_from_wire` → receipts.md A1 + checkpoint.md J1/J2/J3 + PLAN.md P5：从外部给定的连续超时记录恢复第三次尝试，下一拍才执行旧式补偿，终态不重放
- `test_history_cannot_skip_or_replay_work` → checkpoint.md J3 + recovery.md R1 + options.md O2：无故障、错序、越过待确认节点、重复终态、跳号及超预算重发均在构造时拒绝
- `test_history_matches_operator_protocol` → checkpoint.md J1/J3 + options.md O2：按声明校验新旧记录字段、严格类型、错误和重发标志的一致性

- `test_stress_timeout_then_permanent_from_snapshot` → checkpoint.md J3 + receipts.md A1/A2：从空串超时恢复，同文案永久异常终结，重启继续旧式补偿
- `test_stress_forward_retry_before_rollback` → PLAN.md P5 + options.md O2 + incident.md I2 + recovery.md R1/R2：逐拍重启、缓存父值与正向重试不影响零预算补偿和报告
- `test_transfer_basic_independent_release` → options.md O3 + fairness.md F1 + checkpoint.md J1：独立旧式回收先于重发，配置与快照字段保持原样
- `test_transfer_block_through_cached_and_unmanaged` → fairness.md F1/F2 + recovery.md R1 + receipts.md A2：未确认后代跨缓存与非候选节点阻塞祖先，终态失败后祖先先于待重发者
- `test_transfer_multiple_unconfirmed_receipts` → PLAN.md P5 + fairness.md F1/F2 + receipts.md A1/A2：比较实际已尝试次数，多笔超时交错时保持各自错误、序号、隔离及逐拍日志一致
- `test_transfer_replay_requires_exact_ready_winner` → fairness.md F1/F2 + checkpoint.md J3：外部快照逐条校验就绪者、平手次序、解锁与预算，合法双待确认前缀可续
- `test_transfer_all_small_schedules` → fairness.md F1 + receipts.md A2 + recovery.md R1：对三节点全部前向边组合与一至两次尝试组合，穷举合法完整序列，核对按优先级字典序最优的调用历史
