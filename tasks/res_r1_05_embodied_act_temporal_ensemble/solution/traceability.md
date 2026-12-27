# 隐藏验收与条款对应

Zhao et al., Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware (RSS 2023), https://arxiv.org/abs/2304.13705

https://github.com/tonyzhaozh/act, https://github.com/huggingface/lerobot

对照 ACT §IV 的 temporal ensembling、imitate_episodes.py 的 exp_weights 与 LeRobot modeling_act.py 的 ACTTemporalEnsembler。保留零动作，覆盖关系按时间确定。稀疏查询与空档是本任务扩展。

- `test_oldest` → docs/appendix_ensemble.md A1、docs/paper_body.md B1
- `test_expire` → docs/paper_body.md B1、docs/appendix_ensemble.md A1
- `test_stride` → docs/appendix_ensemble.md A1、docs/rollout_notes.md R1、docs/paper_body.md B1
- `test_gap` → docs/rollout_notes.md R1
- `test_default` → docs/table_params.md T1、docs/appendix_ensemble.md A1、docs/paper_body.md B1
- `test_reset` → PLAN.md P1
- `test_snapshot` → docs/rollout_notes.md R2、PLAN.md P1
- `test_invalid` → docs/rollout_notes.md R2
- `test_schedule` → docs/rollout_notes.md R1、docs/rollout_notes.md R2
- `test_parameters` → docs/table_params.md T1
- `test_queue` → PLAN.md P1
