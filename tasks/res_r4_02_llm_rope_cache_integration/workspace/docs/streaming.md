# streaming
S1 保留最早 sink_size 个和最近 window_size 个位置，重叠不重复，按时间顺序存原始 K/V。重排后紧凑编号为 0..N-1，当前查询用 N-1。
S2 设 L=original_max_position，scale=max(1,追加后该层累计 token 数/L)，gain=1+0.1 ln(scale)。每一步按当前尺度与紧凑编号重新编码全部 K 和当前 Q，V 不变，再调用 attention。
