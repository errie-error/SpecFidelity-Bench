# 按勘误修正 GRPO 更新
P1 保持原有 compute_dpo_loss 行为。仅修改 src/alignment.py。
P2 勘误优先。强制去掉 std，使用非对称裁剪、全局 token 均值和 k1。替换原接口为 compute_grpo_loss(logp, old_logp, ref_logp, rewards, response_mask, group_size, eps_low=0.2, eps_high=0.28, beta=0.04)。全空返回 0。
P3 group_advantages(rewards, group_size) 返回同形向量。奖励为有限一维 [B]，正整数非布尔组长须整除 B。三个对数矩阵与布尔 mask 同形 [B,L]，仅有效位置要求有限，其他位置不得参与计算。系数均有限非负。违规抛 ValueError。
