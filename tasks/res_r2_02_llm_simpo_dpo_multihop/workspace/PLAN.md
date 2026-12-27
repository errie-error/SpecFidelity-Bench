# 组合 SimPO 奖励与保守偏好目标
P1 保持原有 compute_dpo_loss 行为。仅修改 src/alignment.py。
P2 compute_simpo_loss(chosen_logp, rejected_logp, chosen_mask, rejected_mask, beta=2.0, gamma_beta_ratio=0.5, label_smoothing=0.0) 返回标量。将无参考奖励接入保守成对分类，按实验记录处理缺失。平滑系数须在 [0,1]，否则抛 ValueError。
