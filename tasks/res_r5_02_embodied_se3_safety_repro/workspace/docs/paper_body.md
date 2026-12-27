# 旋转与刚体对数

B1 两端先单位化，dot<0 翻转后一端。对 alpha∈[0,1] 取最短弧，θ=acos(dot)，正弦权重 sin((1-alpha)θ)、sin(alpha*θ) 除以 sinθ。对齐后 dot>0.9995 改用单位化线性插值。

B2 W=[w]×，θ=||w||，exp=I+sinθ/θ W+(1-cosθ)/θ² W²。log 取 [0,π] 主值旋转向量，零角用连续极限，近 π 用对称部恢复轴、反对称部定向。精确 π 两种符号均可。

B3 令 [R,p] 为 inverse(current_pose)@target_pose。返回拼接的 (J⁻¹p,w)，w=log(R)，J⁻¹=I-W/2+cW²，c=(1-θ/2*cot(θ/2))/θ²，零角极限 1/12。
