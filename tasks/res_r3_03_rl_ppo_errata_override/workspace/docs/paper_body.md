# CleanRL 基线
B1 r=exp(logp-old)，s=min(r A, clip(r,1-eps,1+eps) A)。原版策略损失为 -mean(s)。
B2 原版将新价值限制在 old_values±eps，取限制前后较大平方误差的一半，在整批上平均，另减熵奖励。
B3 approx_kl=mean(r-1-(logp-old))，clipfrac=mean(|r-1|>eps)。
