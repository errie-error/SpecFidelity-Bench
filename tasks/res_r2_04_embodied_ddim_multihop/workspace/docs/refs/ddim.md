# DDIM · 非马尔可夫采样

D1 a=alpha_bar[t]，b 为上一个噪声水平。x0=(x-sqrt(1-a)*eps)/sqrt(a)。sigma=eta*sqrt((1-b)/(1-a))*sqrt(1-a/b)。

D2 输出 sqrt(b)*x0+sqrt(max(0,1-b-sigma²))*eps+sigma*z。无随机项时省去最后一项。
