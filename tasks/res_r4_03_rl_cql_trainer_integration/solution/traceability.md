# 隐藏验收与条款对应

Kumar et al., CQL (NeurIPS 2020) https://arxiv.org/abs/2006.04779

https://github.com/aviralkumar2907/CQL, https://github.com/tinkoff-ai/CORL

CQL(H) 式 (4) 与 d4rl/rlkit/torch/sac/cql.py 的 cat_q、min_qf1_loss 和 CORL algorithms/offline/cql.py 的 cql_qf1_diff 对照。双变量使用未加权差值，离线监督目标和单表梯度按本实验规定。

- `test_density` → docs/paper_body.md B1
- `test_temperature` → docs/paper_body.md B1
- `test_stable` → docs/paper_body.md B1
- `test_dual` → docs/paper_body.md B2
- `test_bounds` → docs/paper_body.md B2
- `test_disabled` → PLAN.md P1
- `test_duplicates` → docs/code_notes.md C1、PLAN.md P2
- `test_bellman` → PLAN.md P2
- `test_stress_dual` → PLAN.md P1、PLAN.md P2、docs/paper_body.md B1、docs/paper_body.md B2
- `test_stress_batch` → docs/code_notes.md C1、PLAN.md P2、docs/paper_body.md B1
- `test_stress_fit` → PLAN.md P2、docs/code_notes.md C1
- `test_stress_candidates` → docs/code_notes.md C1、docs/paper_body.md B1、PLAN.md P2
- `test_legacy_update` → PLAN.md P9
- `test_legacy_train` → PLAN.md P9
- `test_legacy_loss` → PLAN.md P9
