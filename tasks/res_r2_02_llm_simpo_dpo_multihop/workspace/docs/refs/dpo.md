# dpo
D1 DPO 成对分类器以优选奖励减拒选奖励为 logit，本实验再减目标间隔得到 m。正标签损失 logaddexp(0,-m)，整批有效对等权平均。
