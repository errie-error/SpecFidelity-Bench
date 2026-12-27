# 隐藏验收与条款对应

DeepSeek-V3 Technical Report §2.1.2 https://arxiv.org/abs/2412.19437 与 DeepSeek-V2 https://arxiv.org/abs/2405.04434

https://github.com/deepseek-ai/DeepSeek-V3、https://github.com/deepseek-ai/DeepSeek-V2

对照 inference/model.py Gate.forward 与 V3 偏置更新公式。容量无限，采用本地稳定排序与 eps。

- `test_group_sum` → docs/refs/deepseek_v2.md D1、docs/refs/deepseek_v3.md V1（每组三名专家，前两名之和与全组之和排序相反）
- `test_selection` → docs/refs/deepseek_v3.md V1、docs/refs/deepseek_v2.md D1
- `test_unbiased` → docs/refs/deepseek_v3.md V1
- `test_scale` → docs/refs/deepseek_v3.md V1
- `test_ties` → PLAN.md P2、docs/refs/deepseek_v2.md D1
- `test_negative` → docs/refs/gshard.md G1、docs/refs/deepseek_v2.md D1、docs/refs/deepseek_v3.md V1
- `test_batch` → docs/refs/deepseek_v2.md D1、docs/refs/deepseek_v3.md V1
- `test_controller` → docs/refs/deepseek_v3.md V2、docs/refs/switch.md S1、PLAN.md P3
- `test_invalid` → PLAN.md P2
- `test_alias` → PLAN.md P3
- `test_route` → PLAN.md P1
