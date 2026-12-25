D1. export(stream) 延续 closed、archived（批次二维列表）、pending（事件列表）；
正宽度额外且仅增加 windows，内容为已封窗的 summaries（没有时 []），不含尾部。读取不能触发归档。
D2. 展示层所有 name 前拼裁剪后的 prefix，各字段的数值处理见 docs/precision.md F1–2。
render 继续输出等价 JSON，Tracker.report 的 metrics 与 export 相等。

D3. 仅启用回补时，在 D1 基础上再增加且仅增加 updates，供缓存端逐条替换窗口。
它与 B4 流水一一对应，保留原顺序、window、revision 和空撤回；events 中的点与 archived
使用相同的 D2 展示规则。archived 与 windows 始终来自 B3 的生效视图，不能直接展示全部发布历史。
