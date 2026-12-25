# 章节模式上线
P1 从 Search.build 的 options 开始，按 docs/options.md 接入 Settings；parse 输出按 docs/manual.md；Index 和 score 按 docs/relevance.md。保持原有公开签名（Settings 末尾可增字段）。
P2 初建、apply 覆盖/删除、import_lines、snapshot/open 后遵循同一规则；group 仍只过滤候选，统计全局。Hit.label 原样传递，snippet 仍为空格连接的正文 terms。按最终分降序稳定排序，最后截断。
P3 关闭时完全保留原行为，包括 v1 快照格式及标题作为普通正文。

P4 精选是章节模式上的可选结果视图。未启用精选时按原片级召回，启用时只替换 P2 中送入排序器的候选池：由 `Index.candidates` 按 docs/manual.md、docs/relevance.md 形成章节候选，再按 docs/selection.md 选出一组。`rank` 和 `Search` 不变，所有 limit 共用同一候选池；不改变解析结果、倒排、补全、统计或单片 `score` 的意义。
