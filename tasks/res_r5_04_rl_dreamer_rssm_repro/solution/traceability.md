# 隐藏验收与条款对应

Hafner et al., DreamerV3 (2023/2025) https://arxiv.org/abs/2301.04104

https://github.com/danijar/dreamerv3

DreamerV3 的动力学与表征 KL 对照 dreamerv3/rssm.py，想象回报与百分位尺度对应 actor-critic 部分的 lambda-return 和 S。用三状态离散模型、概率插值和价值步长归一化替代神经网络优化。

- `test_lambda_mix` → docs/imagination.md I1
- `test_cut` → docs/imagination.md I1
- `test_bootstrap` → docs/imagination.md I1
- `test_percentile` → docs/imagination.md I2
- `test_ema` → docs/imagination.md I2
- `test_floor` → docs/imagination.md I2
- `test_mix` → docs/appendix_b.md A1
- `test_balanced` → docs/appendix_b.md A1、docs/appendix_b.md A2
- `test_head` → docs/paper_body.md B1、docs/paper_body.md B2、docs/paper_body.md B3
- `test_stress_imagine` → docs/imagination.md I1、docs/imagination.md I3、docs/appendix_b.md A1
- `test_prior` → PLAN.md P1、docs/protocol.md C1、docs/protocol.md C2
- `test_fit` → PLAN.md P1、docs/protocol.md C1、docs/paper_body.md B3、docs/appendix_b.md A2
- `test_calibration` → PLAN.md P2、docs/imagination.md I1、docs/protocol.md C2
- `test_stress_seed` → PLAN.md P1、PLAN.md P2、docs/imagination.md I3
- `test_stress_scale` → PLAN.md P2、docs/protocol.md C1、docs/protocol.md C2、docs/imagination.md I1、docs/imagination.md I2、docs/imagination.md I3、docs/paper_body.md B2
- `test_stress_transition` → docs/imagination.md I1、docs/imagination.md I3、docs/appendix_b.md A1
- `test_legacy_heads` → PLAN.md P9
- `test_legacy_returns` → PLAN.md P9
- `test_legacy_train` → PLAN.md P9
