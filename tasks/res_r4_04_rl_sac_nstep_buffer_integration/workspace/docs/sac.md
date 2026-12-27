# SAC · 软目标
S1 target=reward+discount*mask*(min(next_q1,next_q2)-exp(log_alpha)*next_log_pi)。两路平方误差相加乘 IS，再按批取均值。
S2 自动调温使用当前动作，返回 -log_alpha*mean(log_pi+target_entropy)，不乘 IS。
