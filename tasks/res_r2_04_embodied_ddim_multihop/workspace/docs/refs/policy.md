# Diffusion Policy · 动作对齐

A1 chunk 形状 (...,Tp,D)，当前帧对应 To-1，连续执行 Ta 行。To、Ta 必须为正且窗口完整，否则 ValueError。
