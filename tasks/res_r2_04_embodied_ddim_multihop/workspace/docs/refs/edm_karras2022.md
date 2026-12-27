# Elucidating the Design Space of Diffusion-Based Generative Models

Karras et al. · NeurIPS 2022 · [EDM](https://arxiv.org/abs/2206.00364)

## 噪声尺度与预条件

对照方案把噪声标准差 sigma 直接作为时间坐标。在加性扰动模型 x=y+sigma*n 下，输入幅度随 sigma 明显变化。为使神经网络在宽噪声区间内接收较稳定的输入，去噪器可写成

    D(x,sigma) = c_skip*x + c_out*F(c_in*x, c_noise).

设训练数据的典型标准差为 sigma_data，令 V=sigma²+sigma_data²，则 c_in=1/sqrt(V)，c_skip=sigma_data²/V，c_out=sigma*sigma_data/sqrt(V)。低噪声时跳连保留大部分输入，高噪声时网络承担更多重建工作。这里的系数来自输入与回归目标的尺度分析。若不同执行器的量纲相差悬殊，先统一训练数据尺度有助于解释共享的 sigma_data。

## 二阶积分的评估成本

取单调递减的噪声节点，在当前节点计算 d=(x-D(x,sigma))/sigma。用步长 h=sigma_next-sigma 得到预测点 x_e=x+h*d。若下一节点仍为正，在预测点重新评估去噪器得到 d_e，再以 x+h*(d+d_e)/2 校正。最后到达零噪声时仅用一阶预测，避开端点处的除法。此处预测与校正共享一个积分区间，却访问不同的网络输入。

比较该方案与稀疏采样时，应记录实际网络调用次数。两个节点之间的第二次评估可改善弯曲路径的近似，但在视觉控制周期内也占用推断时间。可固定总调用预算，分别考察节点密度和校正次数对末端位置误差的影响。该对照的 sigma 标记状态本身的噪声水平，与反向转移中新注入扰动的标准差分开记录。
