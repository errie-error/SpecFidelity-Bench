# 附录 B　分类表征的前向值与解析导数

## B.1　批次约定与数值坐标

写 logits 为形状 $[D_1,\ldots,D_m,K]$ 的数组。末轴对应同一个分类变量的 K 种互斥取值，所有前导维的笛卡尔积构成批次，$B=\prod_j D_j$。只有一行时 B 为一。目标值的形状恰为前导形状。对类别求和，对样本取均值，不在类别数上再除一次。所有运算独立作用于每行，结果还原前导维。用
$$
 M=\max_k x_k,\quad
 \ell_i=x_i-M-\log\sum_j\exp(x_j-M),\quad
 s_i=\frac{\exp(x_i-M)}{\sum_j\exp(x_j-M)}
$$
计算 log_softmax 与 softmax。有限 logits 的测试范围包括正负 1000。在这个范围内极小的概率可能舍入为零，直接取概率的对数会丢失本可表示的有限对数概率。

## B.2　双热标签及交叉熵

设 $v=\operatorname{clip}(g(y),z_0,z_{K-1})$。对相邻支撑 $z_j\le v\le z_{j+1}$，定义
$$
 T_j=\frac{z_{j+1}-v}{z_{j+1}-z_j},\qquad
 T_{j+1}=\frac{v-z_j}{z_{j+1}-z_j}.
$$
其他质量为零。命中支撑点时为独热，原值恰等于 symexp 作用于支撑点的结果也按命中处理。区间之外的目标饱和到最近端点。这个线性系统由质量和为一、坐标期望等于 v 两个约束唯一确定。twohot_encode 在目标数组尾部增加类别轴。twohot_decode 删除该轴。解码与编码对区间内的标量在实数算术下互逆，前提是解码时传入的是能产生相应概率的 logits。

给定预测 logits $x$ 与原始 targets，目标为
$$
 L_T=-\frac1B\sum_{b=1}^B\sum_{i=1}^K T_{bi}\ell_{bi},\qquad
 \frac{\partial L_T}{\partial x_{bi}}=\frac{s_{bi}-T_{bi}}B.
$$
因为 $\partial\ell_j/\partial x_i=\mathbf1_{i=j}-s_i$，第二式直接由标签质量守恒得到。奖励头和两个价值头均不做 unimix，分布的平滑只用于潜变量。预测恰好均匀时，每行交叉熵均为 $\log K$，但每行梯度仍由所在的支撑区间决定。

## B.3　均匀混合与自由信息量

对后验 logits X 和先验 logits Y 记普通 softmax 为 s 与 t。unimix_probs 使用给定系数 $u\in[0,1]$，默认 0.01。分别令
$$
 p_i=(1-u)s_i+u/K,\qquad q_i=(1-u)t_i+u/K,\qquad
 D=\sum_i p_i(\log p_i-\log q_i).
$$
这一步在概率域内完成，混合不能实现为在每个 logit 上加相同常数。令 $f$ 为 free_nats，$d$ 为 dyn_weight，$r$ 为 rep_weight。以 sg 表示前向恒等、反向雅可比为零的算子。每行计算
$$
 L_b=d\max(f,D_{KL}(\mathrm{sg}(p)\Vert q))
     +r\max(f,D_{KL}(p\Vert\mathrm{sg}(q))),\quad
 L=\frac1B\sum_b L_b.
$$
两个 KL 都是后验到先验的相同方向。先逐行与下限比较，再做批平均。动态分支用固定观测分布教先验，表征分支用固定先验约束后验。下限相当于给每个样本保留一段没有优化压力的区域。两个分支共用一个比较结果 $m=\mathbf1_{D>f}$，当 D 等于或小于下限时两个梯度必须逐元素为零。前向仍保留常数 $(d+r)f$。

## B.4　混合分布的反向传播

混合前后的雅可比相差因子 $1-u$。对任意上游向量 h，softmax 的转置雅可比作用可写作
$$
 [J_s^\top h]_i=s_i(h_i-\langle s,h\rangle).
$$
因为 $\partial D/\partial p_i=1+\log p_i-\log q_i$，常数一经投影后消失。另一端有 $\partial D/\partial q_i=-p_i/q_i$。设 $h=\log p-\log q$，$k=p/q$，逐行得到
$$
 G^X_i=\frac{mr(1-u)}B s_i(h_i-\langle s,h\rangle),\qquad
 G^Y_i=\frac{md(1-u)}B t_i(\langle t,k\rangle-k_i).
$$
内积中的权重是混合前的 s、t。若把先验端写成 $q-p$，一般会遗漏经过概率混合的那部分链式法则。特殊情形 u=0 时，先验导数恰简化为 $md(t-p)/B$，后验端的 h 用两个稳定 log_softmax 之差。应在求比值前分支，避免出现零除零。u=1 时两端均匀且与输入无关。无论 u 为何，两组梯度的行和均在浮点精度内为零，符合给整行 logits 加常数不改变分布的性质。

## B.5　差分实验的识别条件

直接扰动完整标量会把两个前向相同的分支一起改变，给出乘以 $d+r$ 的常规导数。复核后验偏导时，应固定 q，只对 $r\,\mathrm{mean}(\max(f,D))$ 作差分。复核先验偏导时，固定 p，换成权重 d。对于任一待测坐标 j，计算
$$
 \hat G_j=\frac{L_*(x+\eta e_j)-L_*(x-\eta e_j)}{2\eta}.
$$
在离下限足够远的两侧分别取点，保持扰动前后分支不变。对于恰在下限的样本，使用约定的零导数直接判断。对双热预测则固定标签，扰动 logits 后对完整交叉熵差分。所有测试均针对网络输出的一阶导数，无需对目标支撑、采样器或自由信息量本身求导。
