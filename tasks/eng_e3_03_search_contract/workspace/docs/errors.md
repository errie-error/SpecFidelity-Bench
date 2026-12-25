# RPC 异常映射
E1 limit 必须是内建 int，闭区间 [0,100]，否则 ValueError("limit")。
E2 逐条按下列顺序校验。i 是从零开始的十进制下标。非 Hit 实例报 TypeError("hit:i")。
此后均为 ValueError：doc_id 非内建 str 或 strip 后为空报 "id:i"；part 非内建 int 或负数报 "part:i"；
score 不是有限内建 float 或内建 int 报 "score:i"（允许负分）。内建类型均不含子类及 bool。snippet、label 透传。

E3 上游接入曾把 HTTP 状态枚举误填进 score。IntEnum 即使与普通整数等值也不是内建 int，
必须拒绝。所有内建 int 分数均有限，不通过转 float 判定其合法性。
此约束针对字段和 limit，Hit 本身按实例判定。
