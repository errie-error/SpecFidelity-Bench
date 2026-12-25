# 验收条款映射

- `test_cutover` → PLAN.md P2 + docs/review.md V1–V2：含阈值的高档

- `test_low_band` → docs/adr.md D1 + docs/rfc.md F2 + docs/review.md V1–V2：继承低档

- `test_rating_presence` → docs/review.md V2 + docs/adr.md D2：零评级与缺失

- `test_precision` → PLAN.md P2–P3 + docs/rollout.md S1 + docs/adr.md D2：撤销舍入

- `test_aggregate_first` → docs/rfc.md F1 + docs/review.md V1 + PLAN.md P2：求和后饱和，未登录词计入分母

- `test_global_statistics` → PLAN.md P3 + docs/rfc.md F1：筛选不缩小 BM25 统计范围

- `test_low_band_precision` → PLAN.md P2–P3 + docs/rollout.md S1–S2 + docs/adr.md D1–D2 + docs/review.md V1–V2：低档有无评级均不量化。
- `test_rated_low_band_search` → docs/rfc.md F1–F2 + docs/review.md V1 + docs/adr.md D1–D2 + PLAN.md P2–P3 + docs/rollout.md S1：真实查询的低档评级分与独立调用一致。
