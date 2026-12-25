纸舟画室只在内存中模拟虚构相册工具的业务审批。所有名称都是标签，不解析为系统资源。
本计划优先于 docs，未提及的行为与输入约束沿用现有代码；Python 3.11+。

## P5 队列协议
仅配置含 window 时启用分期模式。Studio.submit 先按 (team,ticket) 查本实例全部历史，
重复则直接返回第一次回执的深副本，无论参数、期号、规则是否改变；包括所有拒绝，不推进期号、
不写日志。手工重置预算不清历史。首次请求按原 Policy 得 Choice，再交 Budget.admit，最后
Journal.record 落单并保存独立回执。run/replay 仍按输入逐个返回，report 的次数和原因只计实际落单。
无 window 时完全保持存量（含重复计费、无 meter、终身额度、open 预览默认 sample）。

## P5.1 冲正通道
启用 `docs/config.md` C2 后，仍先执行 P5 的历史查重。未命中且 job.tool 精确等于配置的冲正工具时，
跳过 Policy 和普通扣量，交 `Budget.reverse(job)`（见 `docs/reversal.md`）；其余仍走 P5。
两条通道共用票号空间、团队时钟、日志、缓存和计数。普通单即使带引用也不改变路由。
仅启用冲正时，report 另加 `settlements`，值为 `Journal.settlements(team)` 的审计结果（J3）；
不得改变历史回执或按回放返回条数重复结算。原 replay、transitions 的逐位置语义不变。

## P5.2 合并退单
仅 C3 开启且冲正引用 `job.notes["of"]` 为字典时，在 P5.1 原通道内改按 `docs/pool.md` 分摊，
成功回执与审计按 `docs/receipt.md` J4。仍只调用一次 `Budget.reverse(job)`，返回格式不变；
整笔共用一个票号、一条回执。其余请求仍按原约定，输入不得改写。无需新增公开方法。
