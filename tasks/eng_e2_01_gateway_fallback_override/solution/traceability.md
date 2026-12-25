# 隐藏验收与条款对应

- `test_final_override` → PLAN.md P1、docs/rollout_429.md G1 覆盖 docs/adr_004.md A1，继承 docs/review.md V2：429 原地重试。
- `test_terminal_set` → docs/review.md V1、docs/adr_004.md A1：500 及集合外状态终止。
- `test_retry_scope` → PLAN.md P2、docs/rollout_429.md G1、docs/review.md V2：跨状态共享、换供应商重置。
- `test_global_cap` → PLAN.md P2、docs/adr_004.md A1、docs/rollout_429.md G1、docs/rfc.md R1–R2：四次截断、末次原样返回。
- `test_last_host` → docs/adr_004.md A2、docs/rollout_429.md G1、docs/review.md V1–V2、docs/rfc.md R1：末家重试、重判与停止。
- `test_single_debit` → PLAN.md P3、docs/adr_004.md A1：降级审计与单次扣费。
前五项共用 run：调用参数与完整轨迹按 docs/rfc.md R2 验收。

- `test_terminal_error_body` → PLAN.md P1–P2、docs/rollout_429.md G1–G2、docs/review.md V2、docs/adr_004.md A1、docs/rfc.md R2：429 原地重试遇 500 提前结束，透传当次非 JSON 错误体。
