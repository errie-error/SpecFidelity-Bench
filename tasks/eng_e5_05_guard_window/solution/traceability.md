# 隐藏验收与条款

- `test_config`：docs/config.md C1：优先级、类型、拷贝与旧模式。
- `test_ledger`：docs/ledger.md B1、B2：期内逆序、相等边界、超额和重置。
- `test_multi_unit_charge`：docs/config.md C1、docs/ledger.md B2、docs/receipt.md J2：两单位乘费率恰好用尽团队额度，回执与账本一致。
- `test_advance_denied`：docs/ledger.md B1、docs/late_case.md L7、docs/receipt.md J2：拒绝推进，迟到压过拒绝并报告请求期。
- `test_retry`：PLAN.md P5、docs/receipt.md J2：拒绝也缓存；跨期重投不得改钟或重算。
- `test_free_preview`：docs/config.md C1、docs/ledger.md B2、docs/receipt.md J2：免费与未配费率。
- `test_replay`：PLAN.md P5、docs/ledger.md B1、B2、docs/receipt.md J2：批次多团队独立计量与报表。
- `test_journal`：docs/receipt.md J1：独立落单接口、精确字段与快照序列化。
- `test_lifetime`：PLAN.md P5、docs/config.md C1：无窗口时重复照扣且不加字段。

- `test_late_allowed_does_not_charge`：docs/config.md C1、docs/ledger.md B1、B2、docs/late_case.md L7、docs/receipt.md J2：策略允许且余额足够的旧单仍须拒绝，保留来源、请求期号与当前余额，不回拨团队时钟。
- `test_reversal_configuration_and_route`：docs/config.md C1、C2、PLAN.md P5.1：开关校验顺序、精确路由、旧模式与空结算表。
- `test_partial_reversal_after_policy_change`：PLAN.md P5、P5.1、docs/reversal.md R1、docs/ledger.md B3、docs/receipt.md J2、J3：策略切换后按成交价分退，超退不耗余量，退清移除用量并保留原回执。
- `test_budget_cross_period_credit_expires`：docs/reversal.md R1、docs/ledger.md B1、B3：独立账本跨期保留未退单位，补额不冲当期用量，可支付及再退，换期失效。
- `test_invalid_reversal_advances_and_late_wins`：docs/late_case.md L7、docs/ledger.md B1、B3、docs/reversal.md R1、docs/receipt.md J2：失败仍换期，迟到压过引用查询，跳期无补额。
- `test_only_paid_originals_are_refundable`：docs/reversal.md R1、PLAN.md P5.1：拒单、免费单、他队原单和冲正单不可退，默认 sample 原单可退且无 key。
- `test_reset_drops_claims_but_not_receipts`：PLAN.md P5、P5.1、docs/ledger.md B3、docs/receipt.md J1、J3：重置按团队清补额和原单，保留独立回执、跨通道去重与审计历史。
- `test_journal_rebuilds_original_periods`：docs/receipt.md J1、J3：独立日志按团队原票归期、追溯净额，补额计入到账期，跳过空行并保护快照。
- `test_replay_reversal_changes_following_admissions`：PLAN.md P5、P5.1、docs/reversal.md R1、docs/ledger.md B3、docs/receipt.md J2、J3：两套策略回放对比，原单失效引起补额、后续审批和冲正连锁变化；重投逐位置比较但不重复记账。
- `test_stress_reborrow_across_three_periods`：PLAN.md P5，docs/ledger.md B3，docs/receipt.md J3：补额支付的新单可再跨期退回，跨通道重投不推进，三期核销一致。
- `test_stress_reset_same_period_and_late_retry`：PLAN.md P5，docs/late_case.md L7，docs/ledger.md B3，docs/receipt.md J3：同一期号重置清可退单，迟到回执不重算，重置前后按期累计。
- `test_transfer_basic_combined_receipt`：PLAN.md P5.2，docs/pool.md A1、A2，docs/receipt.md J4：一次冲正覆盖同一期两单，分项原序且总额归零。
- `test_transfer_credit_tie_and_remaining_claims`：docs/pool.md A2，docs/ledger.md B3，docs/reversal.md R1：等额优先补额再看候选序，独立账本的单票余量同步。
- `test_transfer_replay_split_audit_and_retries`：PLAN.md P5、P5.2，docs/receipt.md J1、J3、J4：混合期退款追溯分项，重投隔离，策略变化使后续扣款与核销连锁改变。
- `test_transfer_pool_boundaries_and_atomic_failure`：docs/config.md C3，docs/late_case.md L7，docs/pool.md A1、A2，docs/ledger.md B3：开关、迟到、重复及无效票、超额原子失败、重置后缓存隔离。
- `test_transfer_bounded_allocation_oracle`：docs/pool.md A2，docs/receipt.md J4：穷举异价双期单位向量，逐一核对约束最优、明细、用量与余额。
- `test_transfer_large_pool_lexicographic_boundary`：docs/pool.md A1、A2：在规模上界恰好达到退款上限，按候选序最大化退回向量而非售出顺序。
