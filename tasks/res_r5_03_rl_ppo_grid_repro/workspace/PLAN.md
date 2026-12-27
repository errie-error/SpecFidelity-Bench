# Grid 复现实验
P1 trainer.train_grid(seed=42, rounds=5, steps=96, epochs=4, batch_size=16, rate=.6, max_norm=.1, target_kl=.03) 返回 (policy, value, history, counts, diagnostics)。history 含初始与每轮后的精确期望回报，counts 是各轮实际更新次数，diagnostics 为每轮 KL 向量列表。
P2 每批先记 KL，严格大于 target_kl 时跳过该批并结束本轮所有剩余 epoch。否则沿负梯度 SGD，同一状态的梯度相加。下一轮重新采样。
P9 保持原有函数和类的调用方式与数值语义。新增接口接受 NumPy 数组，除明确更新的状态外不修改输入。
