# 策略目标
B1 同一问题的 G 条回复连续排列。每条回复共享其自身的组内标准化优势 A。
B2 令 r=exp(logp-old_logp)，每个 token 的损失为 beta*k3 - min(r*A, clip(r,1-c,1+c)*A)。
