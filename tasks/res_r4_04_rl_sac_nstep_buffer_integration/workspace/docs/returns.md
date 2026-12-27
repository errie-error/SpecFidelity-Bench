# Rainbow · 多步回报
N1 满 n 步输出最早窗口并滑动一步。terminated 或 truncated 当步立即输出全部剩余后缀。记录沿用首步 state/action 和末步 next_state、两个标志，reward 为 sum(gamma^k r_k)，discount=gamma^m，m 为实际长度。mask 仅在 terminated 时为 0，否则为 1。
