# 单文档卡片
P1 保持 rank(hits, limit=10)；先按 docs/errors.md 校验 limit，再按输入顺序单遍消费可迭代对象，即使 limit=0 或已满也校验全部，遇首错立即停止。
P2 依 docs/order.md 选每文档唯一代表，再按同一规则全局排序，最后取前 limit 条。返回新 list，保留原 Hit 对象，禁止修改输入。
