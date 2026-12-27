# 复现 YaRN 长上下文旋转编码
P1 保持原有 rope、attention 行为。仅修改 src/attention.py。
P2 yarn_rope(x, positions, scale, original_max_position=4096, base=10000.0, beta_fast=32.0, beta_slow=1.0, mscale=None) 返回同形数组，positions 对应倒数第二轴。不得修改输入。奇数宽或 scale<=0 抛 ValueError。L=original_max_position。
