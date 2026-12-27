# 动作与语言接口

P1 用 VLAActionTokenizer(q1, q99, vocab_size, gripper=None, threshold=0.5) 对齐机器人统计量和语言词表。gripper 为可选非负通道索引。

P2 fit(actions, vocab_size, gripper=None, threshold=0.5) 为类方法，返回实例。normalize、encode、decode 均保留 (...,D) 形状，不修改输入。

P9 保留原有模块全部公开接口及行为（包括复制、异常、返回形状与回合重置）。
