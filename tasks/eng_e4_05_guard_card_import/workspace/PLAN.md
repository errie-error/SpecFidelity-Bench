纸舟画室只在内存中模拟虚构相册工具的业务审批。所有名称都是标签，不解析为系统资源。
本计划优先于 docs，未提及的行为与输入约束沿用现有代码；Python 3.11+。

## P4 迁移窗口
仅扩展 table.load(rows)；parse_row 保持旧单行协议。rows 可为一次性迭代器，元素为旧字符串
或新字典，其他类型行报 format。由空表按输入顺序处理，返回 tuple[Rule,...]。
第一处错误抛 ValueError("row N: CODE")，N 从 1 计物理行。Policy.reload 失败保留原表；
compare 不安装新表，reload 成功继续按最终表顺序报告新增、内容更新，原表顺序报告删除。

## P4.1 离线发布
普通手写行和工具包仍直接写表。另接受 `docs/merge.md` 的发布批次，每批以此前所有行的结果为现场，
不是以 Policy 中已安装的表为现场。要接着旧表修改，可先送入 export() 的各行。不得修改输入；
批次内部错误只报所在外层物理行，不得为定位后续错误继续消费 rows。纯移位不算内容更新，
但 compare 必须反映首命中变化。既有 parse_row、dump 和 Policy 接口不变。

## P4.2 同步首命中
仅在外层额外接受键集恰为 `base`、`next`、`order` 且 order 为字符串 `"merge"` 的发布单。
其他三键形式仍报 schema。先完整执行 `docs/merge.md` M1、M2，再按 `docs/order.md` 合并优先级；
仅取代 `docs/archive.md` L3 的最终排序。两键发布单照旧。所有错误、预演和续传均沿用 P4、P4.1。
