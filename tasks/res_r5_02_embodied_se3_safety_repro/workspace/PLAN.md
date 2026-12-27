# 笛卡尔跟踪实验

P1 在 se3.py 实现 slerp(q0,q1,alpha)、so3_exp(w)、so3_log(R)、se3_error(current_pose,target_pose)。沿用 wxyz 四元数、列向量和 4×4 齐次位姿，输入保持不变。

P2 在 controller.py 实现 CartesianTracker(low,high,radius,v_max,w_max,dt)，提供 project(point)、step(current,target)、track(initial,waypoints,max_steps=1000)。初态可行，限速与 dt 为正。

P3 track 返回 (poses,ends)，poses 为含初态的 (N,4,4) 数组，ends 为各投影航点在 poses 中的零基到达下标。已重合时不推进。每段最多 max_steps 次，超出抛 RuntimeError。位置与转角误差均 <=1e-9 算到达。

P9 保留原有模块全部公开接口及行为（包括复制、异常、返回形状与回合重置）。
