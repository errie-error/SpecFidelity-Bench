# 动作采样

P1 将余弦训练日程、稀疏反推和滚动执行接到 DDIMActionScheduler(steps, inference_steps, clip_sample=False)。公开 betas、alpha_bar、timesteps 数组。

P2 step(x, eps, t, prev, eta=0., z=None) 返回同形新数组，prev 可显式跨步。eta 非零时调用方提供同形 z，不得内部采样。execute(chunk, To, Ta) 独立复制执行段。

P9 保留原有模块全部公开接口及行为（包括复制、异常、返回形状与回合重置）。
