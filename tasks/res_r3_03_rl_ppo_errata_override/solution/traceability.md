# 隐藏验收与条款对应

Ye et al., Mastering Complex Control in MOBA Games with Deep Reinforcement Learning (AAAI 2020) https://arxiv.org/abs/1912.09729, Schulman et al., PPO (2017) https://arxiv.org/abs/1707.06347

https://github.com/vwxyzjn/cleanrl, https://github.com/opendilab/DI-engine

Ye 等的 Dual-Clip 公式对应 ding/rl_utils/ppo.py 的 clip2。cleanrl/ppo.py 的 approx_kl 和 clipfracs 沿用，Huber 和有效格归约为本地勘误。

- `test_negative` → PLAN.md P1、docs/paper_body.md B1、docs/errata.md E1
- `test_positive` → docs/paper_body.md B1、docs/errata.md E1
- `test_lower` → docs/paper_body.md B1、docs/errata.md E1
- `test_custom` → PLAN.md P2、docs/errata.md E1
- `test_invalid` → docs/errata.md E1
- `test_huber` → PLAN.md P1、docs/paper_body.md B2、docs/errata.md E2
- `test_delta` → docs/errata.md E2
- `test_diagnostics` → docs/paper_body.md B3
- `test_padding` → docs/errata.md E3、docs/paper_body.md B3、PLAN.md P2
- `test_nan_slots` → PLAN.md P1、docs/errata.md E3、PLAN.md P2
- `test_empty` → docs/errata.md E3
- `test_total` → PLAN.md P2
- `test_legacy` → PLAN.md P9、docs/paper_body.md B1
