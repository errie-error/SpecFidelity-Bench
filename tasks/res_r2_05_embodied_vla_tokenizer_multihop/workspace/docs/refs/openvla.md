# OpenVLA · ActionTokenizer

V1 使用 256 个等距边界 linspace(-1,1,256)，bin_idx=digitize(x,edges,right=False)-1，token=vocab_size-1-bin_idx。返回整数数组。

V2 逆映射后取相邻边界的算术中心，再逆归一化。256 个编码对应 255 个中心，索引 255 与 254 共享最后中心。
