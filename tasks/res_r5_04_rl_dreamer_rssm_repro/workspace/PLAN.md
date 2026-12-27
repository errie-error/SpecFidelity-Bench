# 三状态想象实验 · 复现计划 2.0

## 目标与材料

复现一条可以逐轮审计的世界模型训练轨迹。以 DreamerV3 的 arXiv:2301.04104v1 为主要依据，结合 DreamerV2 的离散潜变量与 Williams 的 REINFORCE 估计量。本文档组是为 CPU 复现实验编写的方法与补充材料。为便于精确定位误差，本地实验使用查表模型、确定的监督信号和配对采样。网络结构、训练常数和序列化字段均由本实验规定。研究问题是当策略、价值与模型同步改变时，如何保留梯度的方向、目标的时间关系以及可重复的抽样路径。

阅读顺序为 paper_body.md 的模型设定、appendix_b.md 的分类微分、imagination.md 的轮内更新、checkpoint_protocol.md 的轮间状态。公开调用约定以本计划为准，具体公式与顺序由对应章节规定。全部接口在 Python 与 NumPy 下离线运行。仅修改 src/world_model.py、src/advantages.py、src/trainer.py。禁止使用全局 np.random 抽样或设种子，禁止改变全局浮点告警策略。新函数除明确消费的局部 Generator 外均不可写入调用方的数据。输出和内部数值统一用 float64，批次非空，所有对数取自然底。

## 模块边界

在 world_model 中公开以下入口，支持位置参数和同名关键字。bins 的缺省值表示调用原模块的 bins() 所给的支撑。不要遮蔽模块级生成支撑的函数。

```python
twohot_encode(values, bins=bins())
twohot_decode(logits, bins=bins())
unimix_probs(logits, unimix=0.01)
kl_balanced_loss(post_logits, prior_logits, free_nats=1.0,
                 dyn_weight=0.5, rep_weight=0.1, unimix=0.01)
kl_balanced_loss_and_grad(post_logits, prior_logits, free_nats=1.0,
                          dyn_weight=0.5, rep_weight=0.1, unimix=0.01)
twohot_loss(logits, values, support)
twohot_loss_and_grad(logits, targets, support)
```

两个标量损失接口等于相应带梯度接口的首项。KL 的返回顺序为 (loss, d_post_logits, d_prior_logits)，双热交叉熵为 (loss, d_logits)。偏导必须是解析表达式，与对应输入形状相同，不能在训练时做数值差分。在 advantages 提供

```python
lambda_returns(rewards, values, continues, gamma=0.99, lam=0.95)
return_scale(returns, stats=None, decay=0.99)
```

第一个接口返回回报数组，第二个接口按 (新统计向量, 新尺度) 返回。trainer 的公开入口为

```python
train_rssm(seed=42, rounds=40, horizon=4, rate=0.4, slow_tau=0.05,
           actor_lr=0.1, ent_coef=0.01, resume_state=None)
checkpoint_state(state)
```

训练直接返回可恢复的完整字典。checkpoint_state 对它制作独立快照。rounds 是本次新增的轮数。horizon 是每个起点要想象的动作步数。实验输入为正整数轮数与步数、正学习率、介于零与一之间的慢更新系数以及非负熵系数。没有外部环境交互或数据下载。

## 既有调用与验收

保留起始文件中 symlog、symexp、bins、two_hot、decode、discounted_returns、compute_gae、normalize_advantages、rollout、update、train 的调用和原始行为。为兼容早期回放分析脚本，也提供 imagine(prior, rewards, values, horizon, rng)。此独立工具接收 [3,3] 转移 logits、两个已解码的长度三向量和调用者的 Generator。从每个状态分别启动 128 列，每步仅抽一次 rng.random((3,128))，按默认 unimix_probs 的行累积概率选第一个严格超过抽样值的后继。按当前状态读取奖励与 continuation，只有状态 2 的 continuation 为零，仍继续采样。按整条状态路径取价值，以本版默认 lambda_returns 返回 [horizon,3,128]。训练使用 imagination.md 的配对方案。

复核时在光滑点以步长 1e-5 中心差分，rtol=1e-5，atol=2e-9。训练轨迹与独立计算比较允许 rtol=1e-9、atol=1e-11，拆分运行与自身连续运行比较要求逐字节相同。压力实验在输入已构造后连续计算 [8192,41] 的平衡 KL 及梯度、同形 logits 的双热损失及梯度和一次默认四十轮训练，标准 CPU 总耗时须小于 1.0 秒。不得出现 RuntimeWarning 或 ComplexWarning。沿类别与样本维向量化，时间维保留显式递推即可。
