# errata
E1 Dr. GRPO 仅保留组内中心化，空回复也参与组均值。
E2 DAPO 将上下界改为 1-eps_low 和 1+eps_high。所有有效 token 的损失之和除以全批有效 token 数。优势为零的 token 不计算概率比，替代目标直接计零，避免 inf × 0；KL 项照常计算。
E3 实验改用有符号 k1=logp-ref_logp 替换 k3。
