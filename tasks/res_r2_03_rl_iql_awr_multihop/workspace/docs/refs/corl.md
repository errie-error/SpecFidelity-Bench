# CORL · algorithms/offline/iql.py
C1 awr_actor_weights(q_vals, v_vals, beta=3., max_weight=100.) 中 beta 是逆温度。逐样本将 AWR 权重限制到正上限 max_weight，在 exp 前裁剪以避免溢出。
