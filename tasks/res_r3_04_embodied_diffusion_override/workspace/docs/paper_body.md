# Diffusion Policy · 基线记录

B1 原始训练日程不变，alpha_bar=cumprod(1-betas)。基线从零等距选点反转，网络预测 eps，x0=(x-sqrt(1-a)*eps)/sqrt(a)，a=alpha_bar[t]。

B2 确定性反推 sqrt(b)*x0+sqrt(1-b)*eps，b=alpha_bar[prev]，prev<0 时 b=1。
