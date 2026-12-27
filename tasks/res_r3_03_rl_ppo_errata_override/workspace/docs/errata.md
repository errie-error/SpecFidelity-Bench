# 勘误 · 覆盖正文 B1、B2
E1 A<0 才将 s 替换为 max(s,c A)。c<=1 抛 ValueError。
E2 忽略 old_values。令 d=|values-returns|，d<=delta 用 d²/2，其余用 delta*(d-delta/2)，再取平均。
E3 先用布尔 valid 排除 NaN 填充，再进行所有计算（包括 B3）。空批六项均为零。
