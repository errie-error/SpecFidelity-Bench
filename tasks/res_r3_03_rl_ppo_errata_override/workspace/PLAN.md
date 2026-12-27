# 回放复核计划 · 策略优化器 2.0

## 研究问题与证据顺序

同一组旧轨迹在不同分支上得到不同的更新。复现实验需要同时交付标量和对两个网络输出的偏导，以区分观测尺度变化、策略目标变化和实现错误。仅修改 src/losses.py。在 CPU 上用 Python 与 NumPy 实现，不依赖自动微分。四份材料是根据公开工作撰写的本地研究记录，版本号指本项目的实验分支。讨论串是本地事故复盘的模拟记录。不要把组合目标归于任何单篇论文。

冲突按 PLAN > github_issue_412 > paper_v3 > paper_v2 > paper_v1 解决。同一文件中最后的合并决定覆盖早先的建议。每次修订只替换明确讨论的项。例如 v3 增加光滑策略选项，保留 v2 的另一条策略路径。事故处理撤销了价值端的两版提案，未撤销策略端的负优势保护。默认实验沿用 dual_clip。诊断统计跟随事故结论，旧式日志中的全批平均值只用于解释差异。

## 固定的调用约定

两个函数均允许按以下顺序传位置参数或用同名关键字。不要改变默认值。

```python
ppo_errata_loss_and_grad(logp, old_logp, advantages, values, returns, valid,
                         entropies=None, clip_eps=0.2, dual_clip=3.0,
                         rho_bar=None, policy_mode="dual_clip", vf_coef=0.5,
                         ent_coef=0.01, huber_delta=1.0)
ppo_errata_loss(logp, old_logp, advantages, values, returns, valid,
                entropies=None, clip_eps=0.2, dual_clip=3.0,
                rho_bar=None, policy_mode="dual_clip", vf_coef=0.5,
                ent_coef=0.01, huber_delta=1.0)
```

第一项接口返回四元组 (total_loss, d_logp, d_values, metrics)，第二项返回同一计算中的 (total_loss, metrics)。两个偏导为与 logp 同形的 float64 数组，求的是总损失对输入元素的偏导。其余输入均视为常量，包括 entropies。metrics 为普通字典，键恰为 policy_loss、value_loss、approx_kl、clip_frac、dual_clip_frac、valid_count。前五项是未乘超参数的浮点统计，最后一项是有效格总数，返回整数。无额外的时间维或批维。既不写输入，也不保留跨调用状态。所有计算使用双精度，无全局随机数操作，不产生数值告警。

所有数组形状必须完全相同，包括提供的 entropies。valid 必须为布尔类型。拒绝长度一的隐式广播和数值掩码。系数是有限实数标量，clip_eps 和 huber_delta 严格大于零，dual_clip 严格大于一。rho_bar 可以省略或为 None，给定时至少为 1+clip_eps。policy_mode 仅接受区分大小写的 "dual_clip"、"spo"。以上条件在两种模式和空批上均检查，违反任一项抛 ValueError。有效数据是实数，实验取对数差绝对值至 800，优势、价值、目标和熵绝对值至一千，压力实验的正尺度介于 0.01 和 100 之间。无效数据无有限性保证。

## 发布兼容性

保留起始模块的 ppo_loss、value_loss、log_probs、entropy、behavior_cloning、expectile_loss、conservative_loss 及其原有数值语义。另保留第一版回放脚本的适配入口

```python
dual_clip_loss(logp, old, advantage, values, old_values, returns, entropy,
               valid, eps=.2, c=3., delta=1., vf_coef=.5, ent_coef=.01)
```

按新接口的默认策略模式、无上限设置执行，old 为 old_logp，忽略 old_values，eps、c、delta 对应 clip_eps、dual_clip、huber_delta。entropy 在这里总是提供。返回 (total_loss, policy_loss, value_loss, ent_mean, approx_kl, clip_frac)，统计采用新口径。空批六项为零。

## 复核方法

逐元素核对两种模式、两种上限设置与非单位损失权重。光滑点用步长 1e-6 的中心差分，容差 rtol=1e-5、atol=1e-7。不可微的策略连接点按讨论串指定的一侧直接比对。另抽取五十批小矩阵做逐格标量对照。在标准 CPU 环境下，使用形状 (512,64) 的双精度随机批次，掩码约 80% 有效，含正、负及零优势、非零价值残差与触及比率上限的样本。采用 dual_clip 模式，clip_eps=0.23、dual_clip=2.1、rho_bar=3、vf_coef=0.7、ent_coef=0.12、huber_delta=0.8，一次完整前向及反向须少于 0.4 秒。计时从传入已构造的数组开始，包含指标聚合。按有效格向量化即可，无需缓存历史批次。
