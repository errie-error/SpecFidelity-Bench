# 本轮目录查询
P1. search(rows, filters) 只读，一次遍历任意可迭代的实验记录；按输入顺序返回 ID 列表，不去重。
Catalog.select 仍委托同一语义。不得改变提交时的默认值快照与 get 的原始数据。
P2. 组合 docs/prd.md 的来源规则和 docs/api.md 的查询语法；空值按 docs/issue17.md 的结论。

P3. 批量导入和交互查询共用同一目录。键的传递与兼容边界见 docs/import.md；
导入列先按来源解析，再对胜出的值应用查询语法。
