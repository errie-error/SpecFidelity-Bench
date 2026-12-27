# 隐藏验收与条款对应

Black et al., π0 (2024), https://arxiv.org/abs/2410.24164；Lipman et al., Flow Matching (ICLR 2023), https://arxiv.org/abs/2210.02747

https://github.com/Physical-Intelligence/openpi, https://github.com/facebookresearch/flow_matching

对照 openpi/models/pi0.py 的 compute_loss 与 sample_actions、Flow Matching §3 条件速度。偏移网格、RK2 与离散末端处理为本地覆盖。

- `test_path` → docs/paper_body.md B1、docs/errata.md E1
- `test_endpoints` → docs/errata.md E1、PLAN.md P2
- `test_shift` → PLAN.md P1、docs/errata.md E2
- `test_grid` → docs/errata.md E2
- `test_invalid` → docs/errata.md E2
- `test_midpoint` → docs/paper_body.md B2、docs/errata.md E3、PLAN.md P2
- `test_calls` → docs/errata.md E2、docs/errata.md E3
- `test_snap` → PLAN.md P2、docs/errata.md E4
- `test_late` → docs/errata.md E3、docs/errata.md E4
- `test_legacy_flow` → PLAN.md P9
- `test_smoke`（公开） → PLAN.md P9
