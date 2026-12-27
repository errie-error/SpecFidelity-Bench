# collator
M1 每侧 logp 与布尔 mask 同形 [B,L]，两侧长度可不同。只读 True，其他位置可含 NaN。任一侧为空则跳过该对，全部跳过返回 0。
