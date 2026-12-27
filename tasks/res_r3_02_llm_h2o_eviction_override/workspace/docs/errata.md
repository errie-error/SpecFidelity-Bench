# errata
E1 另保护位置小于 sink_size 的项。候选同分淘汰绝对位置最小者，幸存者按原时间顺序存储。
E2 新项旧分为 0。淘汰前所有项同步更新 score=decay*score+attn_step，包含受保护项。
