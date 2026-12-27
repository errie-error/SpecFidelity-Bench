# CQL(H) · 重要性采样
B1 losses.cql_terms(q_data, q_random, q_policy, log_pi, uniform_density, temp=1.) 将 q_random-log(uniform_density) 和 q_policy-log_pi 按列拼为 X。返回 (mean(temp*logsumexp(X/temp, axis=1)-q_data), softmax(X/temp, axis=1))。不除以候选数，数值需稳定。
B2 losses.cql_dual(log_alpha, diff, target_action_gap, dual_lr=.01, min_log_alpha=-5., max_log_alpha=5.) 返回 (alpha_loss, 新 log_alpha)。alpha_loss=-exp(log_alpha)*(diff-target_action_gap)，对 log_alpha 梯度下降后裁至给定区间。
