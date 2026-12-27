# 比赛回放修订版
P1 勘误优先。负优势必须加入 c 下界，价值项改用未裁剪 Huber，所有统计只取有效格，禁止沿用正文的全批 clipped MSE。
P2 dual_clip_loss(logp, old, advantage, values, old_values, returns, entropy, valid, eps=.2, c=3., delta=1., vf_coef=.5, ent_coef=.01) 接收同形数组，old 是旧 logp。返回 (total, policy, value, entropy_mean, approx_kl, clipfrac)。total=policy+vf_coef*value-ent_coef*entropy_mean。
P9 保持原有函数和类的调用方式与数值语义。新增接口接受 NumPy 数组，除明确更新的状态外不修改输入。
