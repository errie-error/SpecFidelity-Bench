# 采样与评估
C1 Grid(2,3) 的位置编码为 2*x+y。one-hot 线性层 policy[4,4] 为 logits，value[4] 为标量预测，均从零开始。trainer.grid_return(policy) 用三步有限期递推求从原点到达目标的概率，目标吸收。
C2 全程共用一个 default_rng(seed)。每轮重置环境，用现有 rollout 和 rng.choice(4,p=策略概率) 收集 steps 步。冻结旧动作 logp、原始 GAE（默认参数）和 returns=旧价值+GAE，尾步用真实后继。每个 epoch 调一次 rng.permutation(steps)，顺序分批，保留短尾批。
