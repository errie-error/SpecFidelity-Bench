# 标量预测
DreamerV3 v1 (2023, symlog 空间 255 个等距支撑点) https://arxiv.org/abs/2301.04104v1
B1 symlog(x)=sign(x) log1p(|x|)，逆变换 symexp 使用 expm1。twohot_encode(values, bins) 先做 symlog 再裁到支撑区间，在相邻点间线性分配单位质量，命中时独热。
B2 twohot_decode(logits, bins) 沿末轴稳定 softmax 后取支撑期望，再做 symexp。两接口省略 bins 时均用 [-20,20] 等距 255 点，保留任意前导维。
