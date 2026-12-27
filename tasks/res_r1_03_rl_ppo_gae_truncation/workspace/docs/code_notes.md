# 采样布局
C1 values 为 (T+1,N)，其余均为 (T,N) NumPy 数组，标志与 valid 是布尔数组。各列独立重置。
C2 valid=False 的格在两函数中输出零，不参与统计并截断递推。前一普通步仍用 V[t] 自举。
