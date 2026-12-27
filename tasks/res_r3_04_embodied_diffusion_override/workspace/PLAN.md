# 部署配置

P1 实现 enforce_zero_terminal_snr(betas) 和 ActionDDIM(betas, steps, low, high)，公开重标定后的 alpha_bar 和 timesteps。

P2 勘误优先于正文。强制零末端 SNR、trailing、v_prediction、逐轴限位，禁用正文的 epsilon 与 leading 默认值。predict(x,v,t) 返回未裁剪 (x0,eps)，step(x,v,t,prev) 返回限位反推结果。

P9 保留原有模块全部公开接口及行为（包括复制、异常、返回形状与回合重置）。
