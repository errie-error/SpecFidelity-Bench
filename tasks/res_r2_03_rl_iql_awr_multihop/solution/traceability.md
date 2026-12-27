# 隐藏验收与条款对应

Kostrikov et al., IQL (ICLR 2022) https://arxiv.org/abs/2110.06169, Peng et al., AWR https://arxiv.org/abs/1910.00177, Nair et al., AWAC https://arxiv.org/abs/2006.09359

https://github.com/ikostrikov/implicit_q_learning, https://github.com/tinkoff-ai/CORL

IQL 式 (5)–(7) 的残差和 Bellman 目标与 critic.py 对照。actor.py 第 14–22 行和 CORL algorithms/offline/iql.py 第 412–422 行均使用乘法逆温度并限制指数权重。

- `test_sign` → PLAN.md P3、docs/refs/iql.md I1、docs/refs/awac.md A1
- `test_symmetric` → docs/refs/iql.md I1
- `test_temperature` → docs/refs/awac.md A1、docs/refs/awr.md W1、docs/refs/corl.md C1
- `test_overflow` → docs/refs/corl.md C1
- `test_snapshot` → PLAN.md P1、docs/refs/iql.md I1、docs/refs/awac.md A1
- `test_bellman` → docs/refs/iql.md I2、PLAN.md P1
- `test_actor` → docs/refs/awr.md W1、docs/refs/awac.md A1、docs/refs/corl.md C1、PLAN.md P1
- `test_polyak` → PLAN.md P2、PLAN.md P1
- `test_defaults` → PLAN.md P1、docs/refs/corl.md C1、docs/refs/iql.md I2
- `test_log_density` → PLAN.md P1、docs/refs/awr.md W1
- `test_keyword` → PLAN.md P9
- `test_heterogeneous` → PLAN.md P1、docs/refs/awac.md A1、docs/refs/corl.md C1、docs/refs/awr.md W1
- `test_old_value` → PLAN.md P9
