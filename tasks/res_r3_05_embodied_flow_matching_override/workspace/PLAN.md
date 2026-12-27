# 动作生成

P1 新增 training_pair(action, noise, t)、time_grid(steps, shift=2.)、sample_actions(field, noise, steps, shift=2., gripper=None)。

P2 按勘误使用噪声端起步、反向偏移网格和 midpoint RK2，禁止照搬正向 Euler。夹爪选用末端吸附，不能提前离散化。输入数组保持不变。

P9 保留原有模块全部公开接口及行为（包括复制、异常、返回形状与回合重置）。
