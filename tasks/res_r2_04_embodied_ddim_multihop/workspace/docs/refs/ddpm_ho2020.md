# Denoising Diffusion Probabilistic Models

Ho, Jain & Abbeel · NeurIPS 2020 · [论文](https://arxiv.org/abs/2006.11239)

## 从转移核到边缘分布

令干净样本为 x_0，前向链在整数时刻 j=1,...,T 注入独立标准高斯扰动。一次转移写作 q(x_j | x_{j-1}) = N(sqrt(1-beta_j) x_{j-1}, beta_j I)。将同一标量方差用于所有坐标，意味着在给定上一步样本后各坐标的扰动相互独立。数据本身仍可包含跨时间、跨关节的强相关性。在动作生成中，整段轨迹对应一个样本，扩散时钟与控制器的物理时钟分开计量。

记 alpha_j=1-beta_j，bar_alpha_j=prod_{i=1}^j alpha_i，空积 bar_alpha_0=1。展开两步可以看清方差的来源。第一次扰动到达第二步时已经衰减，其方差贡献是 alpha_2 beta_1；第二次独立扰动贡献 beta_2。两者之和为 1-alpha_1 alpha_2。继续递推得到任意时刻的边缘分布

    q(x_j | x_0) = N(sqrt(bar_alpha_j) x_0, (1-bar_alpha_j) I)
    x_j = sqrt(bar_alpha_j) x_0 + sqrt(1-bar_alpha_j) epsilon.

这里的 epsilon 汇总了此前所有扰动。训练时只需抽取一个时刻和一个同形高斯张量即可合成网络输入，省去了显式模拟整条链的成本。若误将最后一次扰动当作累计噪声，高噪声区的信号权重会被系统性高估。

## 噪声回归与反演

简化训练目标对 epsilon 和 epsilon_theta(x_j,j) 的逐坐标平方误差求期望。给定观测条件 c，可在回归器中额外输入 c，前向边缘仍保持原式。固定 x_j 后，解上式得到干净估计

    pred_x0 = (x_j - sqrt(1-bar_alpha_j) * eps) / sqrt(bar_alpha_j).

这个代数关系不要求模型恰好预测真实噪声。若预测额外含有误差 delta，干净估计的偏移就是 -sqrt((1-bar_alpha_j)/bar_alpha_j) delta。因此在累计保真度很低时，即使两支预测的差异很小，外推也可能造成大幅越界。后续约束应在明确量纲后施加，避免把标准高斯变量误当成归一化动作。

## 离散实现的核对

对训练表 [beta_1,...,beta_T]，NumPy 表达式 np.cumprod(1.0 - betas) 的第一个元素是 alpha_1。若画图时额外补入初始点 1，曲线会有 T+1 个点；查询模型时必须相应移动索引。以 beta_1=0.1、beta_2=0.2 为例，两项累计值是 0.9、0.72，第二项对应的噪声标准差为 sqrt(0.28)。将同一 epsilon 用于合成和反演可检查下标与平方根是否一致。该检查只依赖前向边缘，因此也适用于另选反向联合分布的采样器。
