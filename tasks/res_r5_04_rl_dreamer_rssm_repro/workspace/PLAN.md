# 三状态世界模型
P1 trainer.train_rssm(seed=42, rounds=40, horizon=4, rate=.4) 返回 (history, 解码奖励, 解码价值, prior logits, 最后百分位向量)。history 为形状 (rounds + 1, 2) 的浮点 NumPy 数组或可转换为该数组的序列，每行是默认平衡 KL 与奖励交叉熵，含初始行和每轮更新后记录。0<rate<1，轮数与步数为正。
P2 按 protocol 先拟合转移与奖励，再用新模型和旧价值想象，最后用整条想象批的尺度调整价值学习率。所有轮次共用 default_rng(seed)。
P9 保持原有函数和类的调用方式与数值语义。新增接口接受 NumPy 数组，除明确更新的状态外不修改输入。
