# 验收依据

Schulman et al. PPO (2017) https://arxiv.org/abs/1707.06347, Ye et al. Dual-Clip (AAAI 2020) https://arxiv.org/abs/1912.09729, van Hasselt et al. PopArt (2016) https://arxiv.org/abs/1602.07714, Xie et al. SPO (2024) https://arxiv.org/abs/2401.16025, Espeholt et al. IMPALA (2018) https://arxiv.org/abs/1802.01561

https://github.com/vwxyzjn/cleanrl/blob/master/cleanrl/ppo.py, https://github.com/opendilab/DI-engine, https://github.com/google-deepmind/scalable_agent

|测试|阶段|诊断|依据|核对项|
|---|---|---|---|---|
|test_signature|cp1_contract|plan_contract|PLAN.md|API and defaults|
|test_parameters|cp1_contract|plan_contract|PLAN.md|Invalid hyperparameters|
|test_shapes|cp1_contract|plan_contract|PLAN.md|No broadcasting|
|test_legacy|cp1_contract|regression|PLAN.md|Starter objectives|
|test_wrapper|cp1_contract|regression|PLAN.md|Wrapper and old adapter|
|test_positive|cp2_fidelity|retrieval|docs/paper_v1_ppo.md|Symmetric envelope|
|test_floor|cp2_fidelity|retrieval|docs/paper_v2_dualclip_popart.md|Negative floor|
|test_spo|cp2_fidelity|core_logic|docs/paper_v3_spo_vtrace.md|Smooth unconstrained surrogate|
|test_cap|cp2_fidelity|retrieval|docs/paper_v3_spo_vtrace.md|Cap before lower bound|
|test_raw|cp2_fidelity|plan_contract|docs/github_issue_412.md|Raw Huber overrides PopArt|
|test_entropy|cp2_fidelity|retrieval|docs/paper_v1_ppo.md|Entropy sign|
|test_ties|cp3_stability|core_logic|docs/github_issue_412.md|Equality uses active derivative|
|test_dual_fd|cp3_stability|core_logic|docs/github_issue_412.md|Dual derivative|
|test_spo_fd|cp3_stability|core_logic|docs/paper_v3_spo_vtrace.md|Quadratic derivative with cap|
|test_huber_fd|cp3_stability|core_logic|docs/github_issue_412.md|Huber joins|
|test_padding|cp3_stability|plan_contract|docs/github_issue_412.md|Remove padding before all operations|
|test_empty|cp3_stability|plan_contract|docs/github_issue_412.md|Empty batch|
|test_extreme|cp3_stability|core_logic|docs/github_issue_412.md|Saturation and neutral actions|
|test_joint_dual|cp4_coupled|plan_contract|docs/github_issue_412.md|Combined dual metrics|
|test_joint_spo|cp4_coupled|plan_contract|docs/paper_v3_spo_vtrace.md|Combined smooth metrics|
|test_random|cp5_stress|core_logic|PLAN.md|Fifty independent masked batches|
|test_speed|cp5_stress|regression|PLAN.md|Vectorized reduction|
