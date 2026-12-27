# 多步 SAC 回放
P1 buffers.PrioritizedNStepBuffer(capacity, n=3, gamma=.99, alpha=.6, eps=1e-6, seed=42) 继承 ReplayBuffer，append 接收 Transition。n 必须为正整数，否则抛 ValueError。公开 priorities 属性，为长度 capacity、按物理槽编号排列的一维浮点数组。保留 ordered 环形顺序，clear 清空待处理队列与优先级。sample(size, beta=.4) 返回 (记录列表, 物理槽索引数组, 权重数组)。
P2 losses.sac_losses(batch, weights, q1, q2, next_q1, next_q2, next_log_pi, log_pi, log_alpha, target_entropy) 前两项直接来自采样，其余为批向量，最后两项为标量。返回 (目标向量, 双 Q 损失, 温度损失)。
P9 保持原有函数和类的调用方式与数值语义。新增接口接受 NumPy 数组，除明确更新的状态外不修改输入。
