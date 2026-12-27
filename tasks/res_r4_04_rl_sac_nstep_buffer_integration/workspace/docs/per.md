# Schaul 等 · 比例优先级
R1 update_priorities(indices, errors) 逐个设 priorities[i]=max(abs(error),eps)。新写入取写入前最大有效优先级，空表取 1。公开 priorities 属性，为长度 capacity、按物理槽编号排列的一维浮点数组。
R2 P 正比于 priorities**alpha。独立 default_rng(seed).choice 按 P 有放回采样。IS=(N P)^(-beta)，除以整个有效表的最大 IS。
