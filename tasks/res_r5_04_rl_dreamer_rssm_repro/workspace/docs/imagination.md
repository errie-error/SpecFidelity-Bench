# 想象轨迹
I1 advantages.lambda_returns(rewards, values, continuation, gamma=.9, lam=.8) 沿首轴逆推 R[t]=r[t]+gamma*c[t]*((1-lam)*v[t+1]+lam*R[t+1])。values 多一个时间步，R[H]=v[H]。
I2 advantages.return_scale(returns, previous=None, decay=.9) 对所有元素取线性插值的 [p05,p95]。首批直接初始化，以后按 decay*previous+(1-decay)*当前 更新。返回 (更新后的向量, max(1, 更新后两端之差))。
I3 trainer.imagine(prior, rewards, values, horizon, rng) 接收转移 logits 和解码后的两个三元向量，返回 [H,3,128] 的默认 lambda_returns。三行分别从 0、1、2 出发，每步用 rng.random((3,128))，选默认 unimix 行累积概率首次严格超过随机数的后继。奖励与 continuation 取当前状态，仅状态 2 的 continuation 为 0，仍继续采样。
