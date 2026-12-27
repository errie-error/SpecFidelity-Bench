# 隐藏验收与条款对应

Haarnoja et al., SAC https://arxiv.org/abs/1812.05905, Schaul et al., PER https://arxiv.org/abs/1511.05952, Hessel et al., Rainbow https://arxiv.org/abs/1710.02298

https://github.com/vwxyzjn/cleanrl, https://github.com/google-deepmind/reverb

PER 式 (1)、(2) 给出采样和校正，Rainbow §2 给出多步目标。对照 cleanrl/sac_continuous_action.py 的 min_qf_next_target。温度按本地 log_alpha 代理目标，非 CleanRL 的 exp(log_alpha) 参数化。

- `test_timeout` → docs/returns.md N1、PLAN.md P1
- `test_terminal` → docs/returns.md N1
- `test_pending` → docs/returns.md N1
- `test_clear` → PLAN.md P1
- `test_invalid` → PLAN.md P1（非正整数、布尔值和非整数均抛 ValueError）
- `test_floor` → docs/per.md R1
- `test_sampling` → docs/per.md R2
- `test_global` → docs/per.md R2、PLAN.md P1
- `test_stress_ring` → PLAN.md P1、docs/returns.md N1、docs/per.md R1（priorities 的长度、浮点类型和物理槽顺序）
- `test_target` → docs/sac.md S1、docs/returns.md N1
- `test_weighted` → docs/sac.md S1、PLAN.md P2
- `test_entropy` → docs/sac.md S2、PLAN.md P2
- `test_stress_terminal` → docs/returns.md N1、docs/sac.md S1、PLAN.md P2
- `test_stress_sampled_loss` → PLAN.md P2、docs/per.md R1、docs/per.md R2、docs/returns.md N1、docs/sac.md S1
- `test_legacy_buffer` → PLAN.md P9
- `test_legacy_loss` → PLAN.md P9
