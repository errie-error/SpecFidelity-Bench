# 隐藏验收与条款对应

Shao et al. (2024), DeepSeekMath, https://arxiv.org/abs/2402.03300

https://github.com/huggingface/trl

对照 DeepSeekMath §3.1 与 trl/trainer/grpo_trainer.py 的组内优势、裁剪目标及 k3 项。采用原始逐序列归约。总体标准差、指数限幅和空行规则按本任务定义。

- `test_groups` → docs/paper_body.md B1、docs/appendix_a.md A1、docs/table_hyperparams.md T1
- `test_epsilon` → docs/table_hyperparams.md T1、docs/appendix_a.md A1
- `test_constant` → docs/appendix_a.md A1、docs/impl_notes.md I1（常数组对数概率差 800）
- `test_shape` → PLAN.md P2
- `test_clip` → docs/paper_body.md B2、docs/table_hyperparams.md T1
- `test_unfavorable` → docs/paper_body.md B2
- `test_kl` → docs/impl_notes.md I2、docs/paper_body.md B2、docs/table_hyperparams.md T1
- `test_clamp` → docs/impl_notes.md I2
- `test_mask` → docs/impl_notes.md I1、docs/appendix_a.md A2、docs/appendix_a.md A1、docs/paper_body.md B2
- `test_empty` → docs/appendix_a.md A2、docs/impl_notes.md I1
- `test_readonly` → PLAN.md P1
- `test_dpo` → PLAN.md P1
