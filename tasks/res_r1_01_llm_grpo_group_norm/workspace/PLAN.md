# 策略更新
P1 保留 compute_dpo_loss 的批均值行为。两个新计算均不得修改输入。
P2 group_advantages 接收一维奖励，返回同形数组。组长为正整数，长度不能整除或维度错误时抛 ValueError。compute_grpo_loss 返回标量。
