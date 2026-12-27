# 隐藏验收与条款对应

Peng et al. (ICLR 2024), YaRN, https://arxiv.org/abs/2309.00071

https://github.com/jquesnelle/yarn、https://github.com/huggingface/transformers

对照 YaRN NTK-by-parts 和温度公式、Transformers modeling_rope_utils.py 与 LlamaRotaryEmbedding。相邻配对沿用本地 rope。

- `test_bounds` → docs/appendix_a.md A1、docs/paper_body.md B1
- `test_clamp` → docs/appendix_a.md A1、docs/paper_body.md B1
- `test_blend` → docs/paper_body.md B1、docs/appendix_a.md A1
- `test_gain` → docs/table_hyperparams.md T1
- `test_temperature` → docs/table_hyperparams.md T1、docs/paper_body.md B1
- `test_override` → PLAN.md P2、docs/table_hyperparams.md T1
- `test_readonly` → PLAN.md P2、docs/paper_body.md B1
- `test_odd` → PLAN.md P2
- `test_rope` → PLAN.md P1
- `test_gqa` → PLAN.md P1
- `test_mha` → PLAN.md P1
