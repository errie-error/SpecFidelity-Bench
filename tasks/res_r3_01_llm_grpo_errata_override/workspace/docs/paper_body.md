# paper body
B1 DeepSeekMath 将连续 G 条回复分组，A=(r-mean)/std。每个 token 用 u=exp(logp-old_logp)，损失 beta*k3-min(u*A,clip(u,0.8,1.2)*A)。k3=exp(ref_logp-logp)-1-(ref_logp-logp)，先逐回复平均再按批平均。
