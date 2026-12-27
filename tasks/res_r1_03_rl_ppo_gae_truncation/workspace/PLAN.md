# 并行采样
P1 compute_gae 只返回原始优势。两函数均返回同形浮点数组，不改输入。保留 discounted_returns 的尾值与折扣语义。
