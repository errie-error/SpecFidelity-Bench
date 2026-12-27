# 复现推测解码与拒绝采样微基准
P1 保持原有 generate、score、KVCache 行为。仅修改 src/decoding.py、src/cache.py、src/tensor_ops.py。
P2 decoding.speculative_decode(target, draft, prompt, limit, gamma=4, eos=None, seed=42) 返回 (含提示的 token 列表, stats, target_cache, draft_cache)。limit 为新增上限，负数或非正整数 gamma 抛 ValueError。生成 EOS 时保留该项并立即结束，不检查提示内的 EOS。
P3 合成模型直接返回概率。draft(tuple前缀) 返回 [V]，target(list[tuple]) 批量返回 [m+1,V]。stats 含 proposed、accepted、target_calls 和 acceptance_rate=accepted/proposed，分母为零时为 0。proposed 计入整块草稿，accepted 只计实际接受项。draft 可以复用输出缓冲区，每次提议须保留当时的概率快照。
