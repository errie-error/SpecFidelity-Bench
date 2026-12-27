# 复现实验勘误

E1 覆盖 B1。输入 N>=2 个 0<beta<1 的值，r=sqrt(alpha_bar)，h=(r-r[-1])*r[0]/(r[0]-r[-1])。返回 1-h²/[1,h[:-1]²]，不修改输入，不截断末项。

E2 取 j=0..steps-1，t_j=rint(N-j*N/steps)-1（平局取偶），使用实际 prev。steps 不在 [1,N] 时 ValueError。

E3 网络输出 v，x0=sqrt(a)*x-sqrt(1-a)*v，eps=sqrt(a)*v+sqrt(1-a)*x。

E4 仅在 B2 代入前按末轴 low、high 截断 x0，保留原 eps。
