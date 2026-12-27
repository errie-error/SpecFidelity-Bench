# 广义优势
B1 对每列逆序计算 delta=r+gamma*next_val-V[t]，A[t]=delta+gamma*lam*A[t+1]。批尾后优势为零，普通步 next_val=V[t+1]。
