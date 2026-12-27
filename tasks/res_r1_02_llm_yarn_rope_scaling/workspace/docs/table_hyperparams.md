# table hyperparams
T1 yarn_mscale(scale, factor=0.1) 当 scale<=1 返回 1，否则为 1+factor ln(scale)。gain 默认取该值，显式 mscale 直接覆盖。
