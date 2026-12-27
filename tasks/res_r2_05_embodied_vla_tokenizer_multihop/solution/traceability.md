# 隐藏验收与条款对应

Kim et al., OpenVLA (CoRL 2024), https://arxiv.org/abs/2406.09246；Brohan et al., RT-2 (2023), https://arxiv.org/abs/2307.15818

https://github.com/openvla/openvla, https://github.com/huggingface/lerobot

对照 prismatic/vla/action_tokenizer.py 的 np.digitize 与 decode_token_ids_to_actions、RT-2 动作序列和 LeRobot 逐轴统计。二值通道是本地配置。

- `test_percentiles` → PLAN.md P2、docs/refs/stats.md L1
- `test_clip` → docs/refs/stats.md L1
- `test_constant` → docs/refs/stats.md L2、docs/refs/openvla.md V1、docs/refs/openvla.md V2
- `test_tail` → docs/refs/rt2.md R1、docs/refs/openvla.md V1、docs/refs/stats.md L1
- `test_centers` → docs/refs/openvla.md V2、docs/refs/stats.md L1
- `test_gripper` → PLAN.md P1、docs/refs/robot.md G1、docs/refs/openvla.md V1
- `test_binary` → docs/refs/robot.md G1、docs/refs/openvla.md V2
- `test_copy` → PLAN.md P2、docs/refs/robot.md G1
- `test_invalid` → docs/refs/rt2.md R1
- `test_legacy_tokenizer` → PLAN.md P9
- `test_smoke`（公开） → PLAN.md P9
