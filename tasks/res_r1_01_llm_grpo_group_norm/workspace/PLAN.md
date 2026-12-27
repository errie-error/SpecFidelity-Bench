# 从组相对奖励到批白化：策略目标的可复现实验

## 研究问题与边界

同一个策略在数学题上生成若干解答。评分器给每条解答一个实数，采样器则留下长度不同的对数概率轨迹。当一个批次同时出现全对的简单题和得分分散的困难题时，「标准化奖励」有两种统计含义。我们希望在完全相同的轨迹上切换这两种估计，并能逐位置解释目标对当前策略的导数。实验固定采样结果、旧策略和参考策略，仅比较目标函数。无需实现生成器、神经网络、自动微分或参数更新。

仅修改 `src/alignment.py`。保留 `compute_dpo_loss(chosen, rejected, beta=0.1)` 的原始批均值与数值稳定性。下面给出其余公开接口，形参顺序也是调用约定。

```python
group_advantages(rewards, group_size, mode="grpo", eps=1e-4)
compute_grpo_loss(logp, old_logp, ref_logp, rewards, response_mask,
                  group_size, clip_eps=0.2, beta=0.04)
compute_grpo_loss_and_grad(logp, old_logp, ref_logp, rewards, response_mask,
                           group_size, clip_eps=0.2, beta=0.04, kl_type="k3",
                           advantage_mode="grpo", reduction="seq_mean")
```

第一项返回独立的 float64 一维优势。第二项返回 Python float，与第三项在相同前八个实参和其余默认值下的首项一致。第三项返回三元组 `(loss, d_logp, stats)`，依次为 Python float、与 logp 同形的独立 float64 数组和普通 dict。输入允许只读，任何返回数组都不得与输入共享内存。所有接口均为确定性计算，无需随机数，不得改变 NumPy 全局随机状态或产生 RuntimeWarning、ComplexWarning。

## 观测量及报告约定

统计量采用固定的 token 总体，以便归约实验共享同一横坐标。stats 恰有以下四个键。令有效集合为 M，行长度为 n_b。只要 M 非空，计数按下表解释。

|键|Python 类型|估计对象|
|---|---|---|
|valid_tokens|int|M 的元素总数 N|
|active_seqs|int|满足 n_b 大于零的行数 K|
|mean_kl|float|当前 kl_type 的逐位置值在 M 上的算术平均，未乘 beta，即使 beta 为零也报告|
|clip_frac|float|M 内严格选中裁剪分支的位置数除以 N，即正优势且 ratio > 1+clip_eps 或负优势且 ratio < 1-clip_eps 的频率|

平局、零优势和不利方向越界均不计入裁剪分子，仍计入分母。全空时两项计数为 0，两个均值按协议记为 0.0，loss 为 0.0，导数矩阵全零。报告协议与优化权重分离，故改变 reduction 不能改变 stats。

正文说明数据生成假设及替代目标。附录 A 给出优势、权重和不可微点约定，KL 附录独立定义数值截断。参数表与实现记录限定可接受的输入、误差及资源。各文档共同定义本次复现，切勿据某一上游版本的默认值补全缺失步骤。
