# 边界
A1 terminated 时 next_val=0。仅 truncated 时取本步 terminal_values，不能使用重置后的观察值。两标志同时成立按 terminated 处理。
A2 任一边界都只保留本步 delta，前一步仍可递推到本步。
