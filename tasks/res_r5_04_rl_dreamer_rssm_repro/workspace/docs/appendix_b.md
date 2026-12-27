# 附录 B · 离散潜变量
A1 unimix_probs(logits, unimix=0.01) 对末轴 K 类返回 (1-u) softmax(logits)+u/K。
A2 kl_balanced_loss(post_logits, prior_logits, free_nats=1., dyn_weight=.5, rep_weight=.1, unimix=.01) 先对两端混合，再计算 KL(stop(post)||prior) 和 KL(post||stop(prior))。每个样本分别取 max(free_nats, KL)，再平均并按两权重求和，返回标量。每行一个分类变量。
