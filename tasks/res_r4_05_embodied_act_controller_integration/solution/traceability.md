# 隐藏验收与条款对应

Zhao et al., Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware (RSS 2023), https://arxiv.org/abs/2304.13705

https://github.com/tonyzhaozh/act, https://github.com/huggingface/lerobot

对照 ACT §IV、imitate_episodes.py 的 exp_weights 和 LeRobot modeling_act.py 的 ACTTemporalEnsembler。离散制动约束是本地扩展。

- `test_oldest` → docs/paper_body.md B1、docs/paper_body.md B2
- `test_expire` → docs/paper_body.md B1、docs/paper_body.md B2
- `test_snapshot` → docs/paper_body.md B1
- `test_stride` → PLAN.md P2、docs/paper_body.md B1、docs/paper_body.md B2
- `test_gap` → docs/paper_body.md B1、docs/safety.md S1
- `test_speed` → docs/safety.md S1
- `test_acceleration` → docs/safety.md S1
- `test_braking` → docs/safety.md S1、docs/safety.md S2
- `test_reset` → PLAN.md P2、docs/paper_body.md B1、docs/safety.md S1
- `test_blend_first` → docs/paper_body.md B2、docs/safety.md S1
- `test_stress_axes` → PLAN.md P1、docs/safety.md S1、docs/safety.md S2
- `test_stress_reversals` → docs/paper_body.md B1、docs/paper_body.md B2、docs/safety.md S1、docs/safety.md S2、PLAN.md P2
- `test_legacy_chunking` → PLAN.md P9
- `test_legacy_controller` → PLAN.md P9
- `test_smoke`（公开） → PLAN.md P9
