# 隐藏验收与条款对应

Liu et al. (2025) Dr. GRPO https://arxiv.org/abs/2503.20783 与 DAPO https://arxiv.org/abs/2503.14476

https://github.com/sail-sg/understand-r1-zero、https://github.com/BytedTsinghua-SIA/DAPO

对照 DeepSeekMath §3.1、Dr. GRPO 去标准差及 DAPO Clip-Higher 与 token-level loss。k1 为本地替换。

- `test_center` → PLAN.md P2、docs/errata.md E1、docs/paper_body.md B1
- `test_higher` → PLAN.md P2、docs/errata.md E2、docs/paper_body.md B1
- `test_lower` → docs/errata.md E2、docs/paper_body.md B1
- `test_unfavorable` → docs/paper_body.md B1、docs/errata.md E2
- `test_global_mean` → PLAN.md P2、docs/errata.md E2、PLAN.md P3
- `test_empty_row` → docs/errata.md E1、docs/errata.md E2
- `test_kone` → docs/errata.md E3、PLAN.md P2
- `test_empty` → PLAN.md P2
- `test_invalid_groups` → PLAN.md P3
- `test_invalid_mask` → PLAN.md P3
- `test_finite` → PLAN.md P3、docs/errata.md E2（常数组对数概率差 800）
- `test_dpo` → PLAN.md P1
