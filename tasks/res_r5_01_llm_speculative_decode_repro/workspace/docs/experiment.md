# experiment
T1 单个 np.random.default_rng(seed)，先顺序 choice(V,p=q) 完成草稿，再逐项 random() < 接受率（概率 1 也消耗），替代和奖励均用 choice(V,p=分布)。
T2 对二元及三元上下文合成模型，首项和后续条件分布应与纯目标采样一致。固定种子组比较两步联合频率，另用离散枚举核查单步分解。
