# 隐藏验收与条款对应

- `test_error_order` → docs/schema.md S1–S2、PLAN.md P2：首错及日志。
- `test_ascii_key` → docs/schema.md S1–S2：字符集和长度边界。
- `test_alias_snapshot` → docs/replay.md K1–K2、docs/schema.md S1、PLAN.md P1–P3：归一、隔离、只写一次。
- `test_conflict_before_debit` → docs/replay.md K1、docs/schema.md S1–S2、PLAN.md P2：冲突与校验无副作用。
- `test_fixed_expiry` → docs/replay.md K2、PLAN.md P1–P2：固定窗口。
- `test_success_only` → docs/replay.md K2、docs/schema.md S2：失败不占键，201 可回放。
- `test_isolation` → PLAN.md P1–P2、docs/replay.md K1：同租户不同键各调用上游、写审计一次；实例、租户与无键请求隔离。

- `test_expired_key_rebinds` → docs/replay.md K1–K2、docs/schema.md S2、PLAN.md P1–P2：右端点以不同签名重投成功，旧签名冲突、新签名在新窗口重放，只有两次上游与审计。
