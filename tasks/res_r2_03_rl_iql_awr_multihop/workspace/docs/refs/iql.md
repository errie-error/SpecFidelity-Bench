# Kostrikov 等 · IQL §4
I1 expectile_loss(diff, tau=.7) 返回 mean(|tau-I(diff<0)| diff²)。价值分支的 diff 取下文 AWAC 的数据动作优势。高分位偏向较好的动作。
I2 Q 分支对数据动作的在线估计做全均方误差回归，目标为 rewards + gamma (1-dones) next_v。
