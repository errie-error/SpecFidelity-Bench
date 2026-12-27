# 数值实现
I1 三组对数概率与布尔 response_mask 同形 (B,L)。仅 True 位置参与运算，提示和填充可含 NaN。优势为零的 token 不计算概率比，替代目标直接计零，避免 inf × 0；KL 项照常计算。
I2 d=ref_logp-logp。k3=exp(clip(d,-20,20))-1-d，仅限制指数输入。
