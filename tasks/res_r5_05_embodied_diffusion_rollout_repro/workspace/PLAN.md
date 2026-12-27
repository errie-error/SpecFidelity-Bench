# 二维避障复现

P1 diffusion.py 提供 predict_noise(x,means,weights,alpha_bar,variance) 与 sample_chunk(means,weights,initial,steps=12,variance=1e-6)。chunking.py 提供 ObservationBuffer(To) 和 execution_slice(chunk,To,Ta)。

P2 controller.py 提供 route_model(history,Tp) 与 DiffusionController(To=3,Tp=10,Ta=2,seed=42)。使用已有 rollout(c,initial,np.add,horizon)，step(observation) 返回二维位移。reset() 清空全部历史、缓存、时钟并重建 default_rng(seed)，不修改输入。

P3 仅考虑正整数参数且 Tp>=To-1+Ta。初始 x 在 [-2.5,-1.5]，|y|<=0.2，连续回放 24 步，所有线段到原点距离须大于 0.55，末点到 [2,0] 距离小于 0.002。按 R3 在每回合首次规划时锁定绕行方向，重规划不得换侧，reset() 解除锁定。

P9 保留原有模块全部公开接口及行为（包括复制、异常、返回形状与回合重置）。
