# 集成 MLA 压缩缓存与吸收式解码
P1 保持原有 KVCache、rope、attention 行为。仅修改 src/attention.py、src/cache.py。
P2 MLACache(capacity) 沿用 KVCache 的 append(layer,c_kv,k_pe)、read、positions、clear 和 reorder(beams)，支持重复父束、独立层和副本读取。每层只存压缩向量与已旋转位置键。
P3 mla_attention(q_nope, q_pe, c_kv, k_pe, w_uk, w_uv, cache, layer=0, absorbed=False) 追加当前块后返回 [B,H,T,V]。输入分别为 [B,H,T,D]、[B,H,T,R]、[B,T,C]、[B,T,R]、[H,C,D]、[H,C,V]。R 为偶数。测试序列不超过容量。两路径误差不超过 1e-6。
