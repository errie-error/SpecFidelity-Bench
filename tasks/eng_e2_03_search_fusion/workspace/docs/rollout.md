# v4 上线附件：离线重放与在线排序对齐
S1 灰度回放发现，提前量化会把分数很近的两条记录变成同分。撤销 adr.md D2 的最终舍入，
适用于 PLAN.md P2 的两个档位及 review.md V2 的未评级分支。保留 D2 对有评级文档的混合比例；
仅展示端可格式化，fuse 与 score 返回未经舍入的计算值。

S2 独立调用 fuse 与线上信号使用同一数值域。lexical 是可转为有限 float 的非负内建 int 或
有限非负内建 float；coverage 和非空 quality 为 [0,1] 内的内建 int 或 float。
quality 也可为 None；bool 不在数值域内。调用方保证输入合法，不要求实现域外校验。
