# GAE 与 PPO
B1 修正 advantages.compute_gae，沿时间逆推 delta=r+gamma*boot-V[t]，A=delta+gamma*lam*A_next。普通步 boot=V[t+1]，truncated 改取 terminal_values[t]，terminated 优先置零。两种边界均切断 A_next。无效格输出零并清空递推。支持 [T] 或 [T,N]，values 多一个尾步，初始尾优势为零。
B2 losses.ppo_gradients(logits, actions, old, adv, values, returns, clip=.2, max_norm=.1) 返回 (逐行 logits 梯度, 逐行价值梯度, KL)。logits 为 [B,K]，其他输入向量均长 B。r=softmax(logits)[action]/exp(old)。损失为 -mean(min(r A, clip(r,1±clip) A))+mean((values-returns)²)/2。边界保留梯度。KL=mean(r-1-log(r))。
B3 两个梯度已除以实际批大小，按拼接后的 L2 范数等比缩到至多 max_norm，再按状态汇总。
