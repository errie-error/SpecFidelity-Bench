# 验收依据

Hafner et al. Mastering Diverse Domains through World Models (2023) https://arxiv.org/abs/2301.04104v1, Hafner et al. DreamerV2 (2020) https://arxiv.org/abs/2010.02193, Williams REINFORCE (1992) https://doi.org/10.1007/BF00992696

https://github.com/danijar/dreamerv3, https://github.com/danijar/dreamerv2

|测试|阶段|诊断|依据|核对项|
|---|---|---|---|---|
|test_api|cp1_contract|plan_contract|PLAN.md|Public signatures|
|test_schema|cp1_contract|plan_contract|docs/checkpoint_protocol.md|Exact state schema|
|test_legacy|cp1_contract|regression|PLAN.md|Legacy training|
|test_copy|cp1_contract|plan_contract|docs/checkpoint_protocol.md|Detached nested data|
|test_encode|cp2_fidelity|retrieval|docs/paper_body.md|Symlog interpolation|
|test_decode|cp2_fidelity|retrieval|docs/paper_body.md|Decode expectation first|
|test_mix|cp2_fidelity|retrieval|docs/appendix_b.md|Uniform mixture|
|test_balanced|cp2_fidelity|core_logic|docs/appendix_b.md|Per-row floor|
|test_lambda|cp2_fidelity|retrieval|docs/imagination.md|Continuation and bootstrap|
|test_scale|cp2_fidelity|retrieval|docs/imagination.md|Percentile endpoints|
|test_decay|cp2_fidelity|core_logic|docs/imagination.md|Exponential smoothing|
|test_kl_fd|cp3_stability|core_logic|docs/appendix_b.md|Branch-specific finite differences|
|test_deadzone|cp3_stability|core_logic|docs/appendix_b.md|Dead zone including equality|
|test_head_fd|cp3_stability|core_logic|docs/appendix_b.md|Cross entropy gradient|
|test_extreme|cp3_stability|regression|docs/appendix_b.md|Extreme logits without underflow divisions|
|test_resume|cp4_coupled|plan_contract|docs/checkpoint_protocol.md|Full continuation|
|test_slow|cp4_coupled|core_logic|docs/imagination.md|Slow critic after fast step|
|test_actor|cp4_coupled|core_logic|docs/imagination.md|Expected action gain|
|test_stream|cp4_coupled|plan_contract|docs/checkpoint_protocol.md|Exact generator consumption|
|test_trajectory|cp4_coupled|core_logic|docs/imagination.md|Coupled gradients, sampling and entropy|
|test_seeds|cp5_stress|core_logic|docs/checkpoint_protocol.md|Multiple seeds and split points|
|test_fuzz|cp5_stress|core_logic|docs/appendix_b.md|Randomized Jacobians|
|test_speed|cp5_stress|regression|PLAN.md|CPU throughput|
|test_legacy_imagine|cp1_contract|regression|PLAN.md|Legacy rollout sampling and bootstrap|
