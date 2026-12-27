# π0 时间约定与数值勘误

E1 覆盖 B1，标量 t=1 为噪声。返回 t*noise+(1-t)*action 和 noise-action。

E2 覆盖 B2，i=0..steps，u=1-i/steps，t=shift*u/(1+(shift-1)*u)。steps 为正整数，shift 有限且正，非法值抛 ValueError。

E3 对相邻点取 dt=t_next-t，先算 k=field(x,t)，再取 x_next=x+dt*field(x+dt*k/2,t+dt/2)。

E4 gripper 为末轴索引时，全部步结束后仅将该通道 >=0.5 置 1.0，否则置 0.0。None 保持连续。
