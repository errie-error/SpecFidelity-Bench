# Diffusers · DDIMScheduler 实验配置

S1 leading 间距为 N//inference_steps，从零取 inference_steps 个倍数再反转。要求 1<=inference_steps<=N，否则 ValueError。prev<0 时 b=1。

S2 本实验 clip_sample=True 同时启用 use_clipped_model_output。先截断 x0 至 [-1,1]，再用 (x-sqrt(a)*x0)/sqrt(1-a) 更新方向 eps。
