# 隐藏验收与条款对应

Chi et al., Diffusion Policy (RSS 2023), https://arxiv.org/abs/2303.04137；Song et al., DDIM (ICLR 2021), https://arxiv.org/abs/2010.02502；Nichol & Dhariwal, Improved DDPM (ICML 2021), https://arxiv.org/abs/2102.09672

https://github.com/real-stanford/diffusion_policy, https://github.com/huggingface/diffusers

对照 Improved DDPM 式 (16)、DDIM 式 (12)(16)、scheduling_ddim.py 的 step 与 diffusion_unet_lowdim_policy.py 的 predict_action（oa_step_convention=True）。显式传入前一时间步和噪声。

- `test_cosine` → docs/refs/improved.md I1、PLAN.md P1
- `test_stride` → docs/refs/scheduler.md S1、PLAN.md P1
- `test_invalid` → docs/refs/scheduler.md S1
- `test_terminal` → docs/refs/improved.md I1、docs/refs/scheduler.md S1、docs/refs/ddim.md D1、docs/refs/ddim.md D2
- `test_jump` → docs/refs/ddim.md D1、docs/refs/ddim.md D2、PLAN.md P2
- `test_variance` → docs/refs/ddim.md D1、docs/refs/ddim.md D2、PLAN.md P2
- `test_clip` → docs/refs/ddim.md D1、docs/refs/scheduler.md S2、docs/refs/ddim.md D2
- `test_window` → docs/refs/policy.md A1、PLAN.md P2
- `test_bounds` → docs/refs/policy.md A1
- `test_legacy_diffusion` → PLAN.md P9
- `test_smoke`（公开） → PLAN.md P9
