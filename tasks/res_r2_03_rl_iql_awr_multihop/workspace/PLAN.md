# 离线批更新
P1 由 refs 中 IQL 两阶段回归接到 AWAC 的数据动作优势，再采用 CORL 的 AWR 参数约定。iql_step_losses(q_target, v, q_pred, rewards, next_v, dones, log_probs, gamma=.99, tau=.7, beta=3., max_weight=100., rate=.005) 接收等长向量，依次返回 (V 损失, Q 损失, 策略损失, 更新后的目标向量)。前三项均使用更新前快照。
P3 在 losses 中补齐所有接口，expectile_loss 同时支持 diff 和旧关键字 residual。
P2 polyak_update(target, online, rate=.005) 将目标向在线值移动 rate 比例。本实验用 q_target 和 q_pred 代表这两个表。
P9 保持原有函数和类的调用方式与数值语义。新增接口接受 NumPy 数组，除明确更新的状态外不修改输入。
