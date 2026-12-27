# appendix a
A1 偶数宽 d，i=0..d/2-1。b(t)=d ln(L/(2πt))/(2 ln(base))，low=max(0,floor(b(beta_fast)))，high=min(d-1,ceil(b(beta_slow)))。gamma=1-clip((i-low)/max(high-low,0.001),0,1)。
