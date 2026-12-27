# 隐藏验收与条款对应

Chi et al., Diffusion Policy (RSS 2023), https://arxiv.org/abs/2303.04137；Lin et al., Common Diffusion Noise Schedules and Sample Steps Are Flawed (WACV 2024), https://arxiv.org/abs/2305.08891

https://github.com/real-stanford/diffusion_policy, https://github.com/huggingface/diffusers

对照 Lin 算法 1、Diffusers scheduling_ddim.py 中 rescale_zero_terminal_snr、trailing 与 v_prediction 分支。逐轴限位为实验扩展。

- `test_rescale` → docs/errata.md E1、docs/paper_body.md B1、PLAN.md P1
- `test_zero` → docs/errata.md E1、PLAN.md P2
- `test_trailing` → docs/errata.md E2、PLAN.md P2
- `test_single` → docs/errata.md E2
- `test_invalid` → docs/errata.md E2
- `test_endpoint` → docs/errata.md E3、docs/errata.md E1、PLAN.md P2
- `test_velocity` → docs/errata.md E3
- `test_limits` → docs/errata.md E4、docs/paper_body.md B2、PLAN.md P2
- `test_direction` → docs/paper_body.md B2、docs/errata.md E3、docs/errata.md E4
- `test_legacy_diffusion` → PLAN.md P9
- `test_smoke`（公开） → PLAN.md P9
