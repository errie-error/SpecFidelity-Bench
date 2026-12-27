# 动作生成实验协议 2.0

仅在 src/diffusion.py 增加 DDIMActionScheduler。保留 linear_schedule、cosine_schedule 和 Diffusion 的全部行为。使用 CPU、NumPy 与标准库。docs/refs 下是中文研究摘编与迁移推导，非逐字引文。本实验只采用以下六项，其他十二份仅供对照。论文给出数学模型，下面固定代码接口与复现实验选择。

|采用的工作|文件|负责的环节|
|---|---|---|
|Ho 等 DDPM|ddpm_ho2020.md|前向边缘与噪声参数化|
|Nichol 与 Dhariwal Improved DDPM|iddpm_nichol2021.md|余弦离散化|
|Song 等 DDIM|ddim_song2021.md|跳步、方差和方向修正|
|Ho 与 Salimans CFG|cfg_ho2022.md|双分支合成|
|Saharia 等 Imagen|imagen_thresholding2022.md|动态阈值|
|Chi 等 Diffusion Policy|diffusion_policy_chi2023.md|观测对齐与滚动执行|

## 构造与时间坐标

`DDIMActionScheduler(steps, inference_steps, clip_sample=False, dynamic_thresholding=False, thresholding_percentile=0.995, clip_range=1.0)`

整数 N=steps >= K=inference_steps >= 1。无论开关如何，均要求 0 < thresholding_percentile <= 1、clip_range > 0。两开关为布尔选项，同时打开时只做动态阈值。公开长度 N 的 float64 向量 betas、alpha_bar 和长度 K 的整数向量 timesteps。论文第 j 次加噪（1..N）对应代码 t=j-1，故 alpha_bar[0] 已含第一步噪声。论文干净端 j=0 用 prev=-1 单独表示，禁止负下标取表。沿用 leading 网格 np.arange(K)[::-1] * (N // K)，余数舍去。例如 N=18,K=5 取 [12,9,6,3,0]。反推的 prev 是下一项，末项接 -1。

## 数组与单步接口

以下非法输入均抛 ValueError。整数参数接受 Python 与 NumPy 整数，排除布尔值。数值系数须为有限实标量。扩散张量为非空、至少一维、元素有限的实数数组，计算及返回用 float64。所有输出与输入独立，不得原地写入。仅允许日程标量和保留维度的统计量广播。

- `guided_noise(eps_uncond, eps_cond, guidance_scale=1.0)` 两支严格同形，w=guidance_scale >= 0。采用条件系数约定，0 取无条件，1 取条件，详见 CFG 摘编。
- `threshold_x0(pred_x0)` 动态模式用 Imagen 的线性插值分位数，二维及以上第一轴为批，向量整体为一个样本。静态模式截到 [-clip_range, clip_range]，都关闭则复制。
- `step(x, eps, t, prev, eta=0.0, z=None)` 要求整数 0 <= t < N、-1 <= prev < t，可脱离网格。eps.shape 必须完全等于 x.shape，标量和可广播的不同形状一律拒绝。0 <= eta <= 1；eta > 0 时即使 prev=-1 也必须传入与 x 完全同形的有限 z，eta=0 忽略 z。函数自身不采样。先按 DDPM 还原干净预测，再做阈值处理，按 DDIM 摘编重新求有效噪声、方向和随机增量，返回同形数组。
- `execute(chunk, To, Ta)` 对形如 (..., Tp, D) 的动作数组按 Diffusion Policy 摘编取完整窗口，保留 dtype 与所有前导维度，返回独立副本。要求 To、Ta 为正整数，越界报错。

## 反推循环与可重放记录

`denoise_loop(x_init, eps_fn, eta=0.0, guidance_scale=1.0, seed=42, resume_state=None, stop_after=None) -> (x_out, state)`

eta 和 guidance_scale 始终按上述区间验证。每步调用一次 eps_fn(x, t)，t 是训练表索引。回调返回单个数组时对任何合法 w 都直接使用，返回二元 tuple (eps_uncond, eps_cond) 时总是调用 guided_noise，两支都与 x 同形，即使 w=1。回调须确定且无外部状态。每次新运行用非负整数 seed 创建局部 np.random.default_rng(seed)，禁止修改全局随机状态。eta > 0 时每次调用 step 前按顺序取一次 rng.standard_normal(x.shape)，包括末步；eta=0 不消耗随机数。

stop_after=None 跑到结束，非负整数 k 表示本次至多执行 k 步，允许 0 和超过剩余长度。返回独立的 x_out 及恰含以下三键的 dict，嵌套对象也须独立。

|键|含义|
|---|---|
|next_index|下次读取 timesteps 的整数位置，范围 [0,K]，K 表示完成|
|x|与 x_init 同形的 float64 当前轨迹副本|
|rng_state|局部 rng.bit_generator.state 的深拷贝，指向下一次抽样|

恢复时提供原配置、同形 x_init、相同回调和系数，使用快照 x 替代初值并恢复生成器状态，新的合法 seed 不影响结果。缺键、多键、非法位置、形状不符或无法装载的生成器状态均报 ValueError。不得消耗或改写传入快照。相同 NumPy 环境下任意分段应与连续运行逐位相同，包括结束后再次恢复。
