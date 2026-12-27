# 隐藏验收与条款对应

Schulman et al., GAE (2015) https://arxiv.org/abs/1506.02438, PPO (2017) https://arxiv.org/abs/1707.06347

https://github.com/vwxyzjn/cleanrl, https://github.com/DLR-RM/stable-baselines3

GAE §3 的 TD 残差加权和对应 cleanrl/ppo.py 的 lastgaelam 逆推。超时补偿等价于 stable_baselines3/common/on_policy_algorithm.py 中对 reward 加 gamma*terminal_value 再切断轨迹。掩码和总体方差按本实验规定。

- `test_tail` → docs/paper_body.md B1、docs/table_defaults.md T1
- `test_end` → docs/appendix_timeouts.md A1、docs/appendix_timeouts.md A2
- `test_timeout` → docs/appendix_timeouts.md A1、docs/paper_body.md B1
- `test_cut` → docs/appendix_timeouts.md A2、docs/paper_body.md B1
- `test_columns` → docs/code_notes.md C1、docs/paper_body.md B1、docs/appendix_timeouts.md A1、docs/appendix_timeouts.md A2
- `test_padding` → docs/code_notes.md C2、docs/paper_body.md B1
- `test_global` → docs/table_defaults.md T1、docs/code_notes.md C2
- `test_constant` → docs/table_defaults.md T1
- `test_inputs` → PLAN.md P1
- `test_bootstrap` → PLAN.md P1
