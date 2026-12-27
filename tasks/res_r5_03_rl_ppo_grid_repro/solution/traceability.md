# 隐藏验收与条款对应

Schulman et al., PPO (2017) https://arxiv.org/abs/1707.06347, Schulman et al., GAE https://arxiv.org/abs/1506.02438

https://github.com/vwxyzjn/cleanrl

PPO 式 (7) 的分段梯度与 cleanrl/ppo.py 的 pg_loss、approx_kl 对照。GAE §3 对应逆序递推。固定小网格、未标准化优势、SGD 和更新前逐批停机均为本地复现实验。

- `test_timeout` → docs/paper_body.md B1
- `test_terminal` → docs/paper_body.md B1
- `test_padding` → docs/paper_body.md B1
- `test_tail` → docs/paper_body.md B1
- `test_columns` → docs/paper_body.md B1
- `test_surrogate` → docs/paper_body.md B2
- `test_kl` → docs/paper_body.md B2
- `test_joint` → docs/paper_body.md B2、docs/paper_body.md B3
- `test_baseline` → docs/protocol.md C1
- `test_improvement` → docs/protocol.md C1、docs/protocol.md C2、PLAN.md P1
- `test_stop` → PLAN.md P1、PLAN.md P2、docs/paper_body.md B2
- `test_stress_tail_batch` → docs/protocol.md C2、PLAN.md P1、PLAN.md P2
- `test_stress_replay` → PLAN.md P1、docs/protocol.md C2
- `test_stress_snapshot` → PLAN.md P1、docs/protocol.md C2、docs/paper_body.md B1、docs/paper_body.md B2、docs/paper_body.md B3、PLAN.md P2
- `test_returns` → PLAN.md P9
- `test_rollout` → PLAN.md P9
- `test_legacy_loss` → PLAN.md P9
