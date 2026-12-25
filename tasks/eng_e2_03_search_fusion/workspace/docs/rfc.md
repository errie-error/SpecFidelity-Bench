# RFC v1 / 信号口径
F1 lexical 是各不同命中词的原始 BM25 之和（非负）；coverage 是命中不同查询词数 / 全部不同查询词数，空查询按 0，分母含未登录词。score 所收 query 是已分析去重的词序列。
F2 相关性 R = w × 词法信号 + (1−w) × coverage，词法信号用 lexical，w=0.7。
F3 最终分 0.8R + 0.2quality，quality 为 [0,1] 或 None，缺失按零，round 到 3 位小数。
