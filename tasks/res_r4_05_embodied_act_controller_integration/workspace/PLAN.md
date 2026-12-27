# 关节控制接入

P1 在 chunking.py 修复 ActionChunkEnsembler(K, action_dim, q=1, m=0.01)，在 controller.py 新增 SafeController(policy, ensemble, low, high, v_max, a_max, dt)，复用 rollout。

P2 继承 Controller 的 step(observation) 查询节奏与 reset()。初始位置和上一步增量均为零，reset 清空全部历史。返回独立位置副本。旧 Controller 仍仅执行原有截断。

P9 保留原有模块全部公开接口及行为（包括复制、异常、返回形状与回合重置）。
