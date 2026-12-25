## J1 分期快照
Journal.record(job, choice, *, meter=None) 非 None 时在原七字段外仅加 meter 字典，
输入、返回、存档和查询相互深隔离。lines 仍是紧凑递归键排序的中文原文 JSON 行，无尾换行。
## J2 计量口径
分期落单一律带 meter，且恰含 period（本次请求期号，迟到时见 `late_case.md` L7）、charged（实际扣量）、
left（处理后该团队当前余额）。原字段取最终 Choice 与原 Job，跨期后历史回执不更新。
冲正沿用三个字段，charged 为退回额度的相反数（失败为 0），period 仍为请求期。

## J3 凭回执复核
`Journal.settlements(team)` 只依该团队已存档回执，按期号升序返回独立字典列表。只列出现过
非零 charged 的请求期；无 meter 或 charged 为 0 的行略过，空表返回 `[]`。
每期恰含以下字段（金额均以额度计，缺项计 0）：

- `period`：期号；`gross`：该期所有正扣量之和。
- `refunded`：原单在该期的累计退款正数，包含后一期才退的部分；`net` = gross − refunded。
- `credit_in`：本期收到的上期补额总数，不含当期退量；后续花掉或过期也不改该历史总数。

例如第 0 期扣 6，第 1 期只退上期 2，则第 0 期净额 4，第 1 期净额 0、补额 2。
独立审计输入保证来自合法落单序列，负扣量的 notes.of 指向同团队此前正扣量的票据。
按落单记录累计，reset 后同一期号仍合计；不是从当前余额倒推历史。

## J4 合并退单凭证
仅 P5.2 成功时，J2 的 meter 另加 `parts`。按 `pool.md` A1 顺序仅列非零分项，
每项恰为 `{"ticket":原票号,"units":退回单位数,"amount":退款正数}`，charged 为金额和的相反数。
原 notes 保持原样，仍遵守 J1。J3 审计这类负扣量时，改按每个分项的 ticket 追溯原期、
以 amount 累计 refunded 和适用的 credit_in，不再另计总额。独立审计同样保证分项有效。
