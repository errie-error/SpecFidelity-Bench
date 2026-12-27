# 按流式勘误修正 H2O 淘汰策略
P1 保持原有 KVCache 行为。仅修改 src/cache.py。
P2 H2OCache(capacity, sink_size=1, recent_size=1, decay=0.9) 单流，容量为正整数，两段长度为非负整数且总和不超过容量，0<=decay<=1。违规则 ValueError。覆盖正文，固定 sink，先衰减再累加，平分淘汰最老，保留时间顺序。
P3 append(key, value, attn_step) 每步追加一个向量对，注意力向量按旧缓存顺序并在末尾含新项，长度错误抛 ValueError。read() 返回堆叠的 (keys, values) 副本，positions 和 scores 为对齐的一维数组，绝对位置从 0 递增。空缓存调用 read() 抛 KeyError，与 KVCache.read 读取不存在的层一致。
