# 验收溯源

- `test_scopes`：docs/review.md C1 + docs/adr.md D1 + PLAN.md P3 分组与豁免
- `test_zero`：PLAN.md P2 覆盖 docs/adr.md D1 零预算
- `test_budget`：PLAN.md P2–3 + docs/review.md C2 最新占位、降序选取
- `test_latest_tie`：docs/rfc.md R1–2 经 PLAN.md P1 继承
- `test_backfill`：docs/rfc.md R1 + docs/adr.md D2 + docs/scoring.md Q1–2 + docs/review.md C2 + PLAN.md P3–4 非有限档
- `test_score_ties`：docs/rfc.md R1 + docs/review.md C2 + PLAN.md P2 浮点并列与去重
- `test_prune`：docs/rfc.md R1 + PLAN.md P3 + docs/adr.md D1 试删与锁定

- `test_delayed_scores`：PLAN.md P2–4 + docs/rfc.md R1 + docs/adr.md D2 + docs/scoring.md Q1–2 + docs/review.md C2 缺字段、None 与负分的补位顺序
- `test_interleaved_quotas`：PLAN.md P1–4 + docs/review.md C1–2 + docs/adr.md D1–2 + docs/scoring.md Q1 分组、锁定豁免、零分与交错输出
