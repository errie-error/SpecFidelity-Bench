# 隐藏验收与条款对应

Chi et al., Diffusion Policy (RSS 2023), https://arxiv.org/abs/2303.04137；Song et al., DDIM (ICLR 2021), https://arxiv.org/abs/2010.02502

https://github.com/real-stanford/diffusion_policy, https://github.com/huggingface/diffusers

对照 Diffusion Policy 的 predict_action、conditional_sample 与 DDIM 式 (12) 的 eta=0 更新。混合得分由高斯卷积后对 log p_t 求导。折线路径、混合先验和反馈融合为本地合成实验。

- `test_buffer` → docs/benchmark.md R1、PLAN.md P1
- `test_slice` → docs/benchmark.md R1、PLAN.md P1
- `test_prior` → docs/benchmark.md R2、PLAN.md P2
- `test_variance` → docs/paper_body.md B1、docs/paper_body.md B2
- `test_responsibility` → docs/paper_body.md B1、docs/paper_body.md B2
- `test_stable` → docs/paper_body.md B1、docs/paper_body.md B2
- `test_loop` → docs/paper_body.md B1、docs/paper_body.md B2、docs/paper_body.md B3
- `test_blend` → docs/benchmark.md R1、docs/benchmark.md R2、docs/benchmark.md R3、docs/benchmark.md R4
- `test_partial` → docs/benchmark.md R3、docs/benchmark.md R4、PLAN.md P2
- `test_reset` → PLAN.md P2、docs/benchmark.md R3
- `test_stress_goals` → PLAN.md P3、docs/benchmark.md R2、docs/benchmark.md R3、docs/benchmark.md R4
- `test_route_commitment` → PLAN.md P3、docs/benchmark.md R3、R4（逐步重规划同侧绕行）
- `test_stress_modes` → PLAN.md P3、docs/paper_body.md B1、docs/paper_body.md B3、docs/benchmark.md R2、docs/benchmark.md R4
- `test_legacy_diffusion` → PLAN.md P9
- `test_legacy_chunking` → PLAN.md P9
- `test_legacy_controller` → PLAN.md P9
- `test_smoke`（公开） → PLAN.md P9
