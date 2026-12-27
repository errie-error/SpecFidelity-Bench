# Schulman 等，PPO（2017）

令 r 为新旧策略概率之比。代理目标取 r*A 和 clip(r,1-e,1+e)*A 的较小值，限制策略更新。
