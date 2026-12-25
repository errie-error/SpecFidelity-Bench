R1. 每行有 id；defaults、env、labels 均为可省略的字典，值为字符串或 None。
逐键取最高优先来源，提交 labels 高于容器 env，高于 defaults。同一键的判定见 docs/import.md M1。
R2. 多个过滤键须全部满足；无过滤则全选。
