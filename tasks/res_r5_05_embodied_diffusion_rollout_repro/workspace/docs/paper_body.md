# 条件混合去噪

B1 means 为 (2,Tp,2)，weights 为正先验。各分量在整条轨迹上为各向同性高斯，方差 variance。a=alpha_bar，V=a*variance+1-a，r_k=x-sqrt(a)*means[k]。用稳定 softmax(log(weights[k])-sum(r_k²)/(2V)) 求整块责任度 h_k。

B2 score=-sum_k h_k*r_k/V。返回噪声 -sqrt(1-a)*score。逐帧独立算责任度会混合两条绕行路线。

B3 取现有 cosine_schedule(steps) 的累乘信号功率，x 从 initial 开始按 t=steps-1..0 调用 B2，x0=(x-sqrt(1-a)*eps)/sqrt(a)，再令 x=sqrt(b)*x0+sqrt(1-b)*eps，b 为前一项或末步的 1。不裁剪，不加噪。
