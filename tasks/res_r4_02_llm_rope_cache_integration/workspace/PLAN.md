# 集成动态 YaRN 与流式注意力缓存
P1 保持原有 KVCache、rope、attention 行为。仅修改 src/attention.py、src/cache.py。
P2 SinkKVCache(sink_size, window_size) 继承 KVCache 接口，sink_size>=0，window_size>=1，否则 ValueError。positions(layer) 返回绝对位置，relative_positions(layer) 返回紧凑位置。按层独立，支持块追加、clear、重复父束 reorder、读取副本。
P3 decode_step(q, k, v, cache, layer=0, original_max_position=4096) 接受原 attention 布局的单步 [B,H,1,D] 张量，支持 GQA，追加后返回同布局注意力输出。yarn_rope(x, positions, scale, original_max_position=4096, base=10000.0, beta_fast=32.0, beta_slow=1.0, mscale=None) 使用默认 gain 或显式覆盖。
