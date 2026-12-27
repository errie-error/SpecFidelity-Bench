# Improved DDPM · 余弦日程

I1 N=steps，f(i)=cos²((i/N+0.008)/1.008*π/2)。第 i 项 beta=min(1-f(i+1)/f(i),0.999)，从零编号。alpha_bar 是 1-beta 的累乘。
