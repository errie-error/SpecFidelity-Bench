v1 / R1. survivors(items, limit) 只读可迭代记录；id 是全局唯一字符串，run 为字符串，step 为非负整数，
可缺省 pinned（默认 False）和 score（默认 None；否则 float）。limit 为整数，负数抛 ValueError("limit")。
R2. 共享全局配额，锁定项必留且占配额。普通项优先保障最大 step 的一项，同 step 取 id 字典序最小。
R3. 余量按 loss 即 score 越小越好，缺失或非有限值不入选，返回排名顺序。
