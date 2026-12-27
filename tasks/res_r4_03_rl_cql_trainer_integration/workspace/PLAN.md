# 单表离线实验
P1 在 trainer 中实现 cql_step(table, states, actions, targets, random_actions, policy_actions, log_pi, uniform_density, rate=.1, min_q_weight=1., temp=1., log_alpha=None, target_action_gap=0., dual_lr=.01, min_log_alpha=-5., max_log_alpha=5.)。返回更新前的 (diff, alpha_loss) 和新 log_alpha 组成的三元组。关闭双变量时后两项为 0 和 None。
P2 用快照对 mean((q_data-targets)²)/2 + min_q_weight * alpha * diff 做一次原地 SGD。alpha 默认 1，开启时用更新前值。targets 是固定的 Bellman 标签。
P9 保持原有函数和类的调用方式与数值语义。新增接口接受 NumPy 数组，除明确更新的状态外不修改输入。
