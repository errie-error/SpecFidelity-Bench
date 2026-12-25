# 热更新迁移
P1 只改 index.py。保持现有构造、映射及方法接口。先按 docs/batch.md 暂存，非空变更按 docs/relocation.md 判定整篇命中，再按 docs/cache.md 处理未命中与发布。不要求多线程控制。
P2 与最终文档有序序列全量建库等价，包括 passages 和每个词内的 posting 迭代顺序、长度统计、候选、同分顺序、补全和 v1 快照。词典顶层词间顺序不作要求。
快照等价指分别经 json.loads 解析后用 Python == 比较相等，保留文档数组顺序，不要求 JSON 文本逐字节一致。
P3 `Search.open` 从 v1 文档重建的索引就是首个可复用版本；`import_lines`、`delete_group` 与直接 `apply` 共用发布和读者协议，不向快照增写缓存。
P4 为 `Index.apply(changes, *, align=False)` 增加仅本批有效的布尔开关。省略或 False 完全沿用 P1–P3；True 时依 docs/alignment.md 调整未命中文档的片段复用，其他协议不变。调用方保证传入布尔值。
