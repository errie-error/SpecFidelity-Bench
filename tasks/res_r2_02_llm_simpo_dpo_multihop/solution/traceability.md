# 隐藏验收与条款对应

Meng et al. (NeurIPS 2024), SimPO https://arxiv.org/abs/2405.14734 与 DPO https://arxiv.org/abs/2305.18290

https://github.com/princeton-nlp/SimPO、https://github.com/eric-mitchell/direct-preference-optimization、https://github.com/huggingface/trl

对照 SimPO §3、simpo_trainer.py 和 DPO trainers.py 的损失，采用 TRL 风格的 label_smoothing。空行处理按本地记录。

- `test_length` → docs/refs/simpo.md S1、docs/refs/collator.md M1、docs/refs/dpo.md D1
- `test_gap` → docs/refs/simpo.md S1、docs/refs/dpo.md D1
- `test_flip` → docs/refs/cdpo.md C1、docs/refs/dpo.md D1
- `test_padding` → docs/refs/collator.md M1、docs/refs/simpo.md S1
- `test_skip` → docs/refs/collator.md M1、PLAN.md P2
- `test_empty` → docs/refs/collator.md M1
- `test_stable` → docs/refs/dpo.md D1、docs/refs/cdpo.md C1
- `test_mean` → docs/refs/dpo.md D1、docs/refs/simpo.md S1
- `test_noise` → PLAN.md P2
- `test_dpo` → PLAN.md P1
