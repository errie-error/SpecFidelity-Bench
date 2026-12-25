## R1 凭原单冲正
启用 C2 时，Budget.admit 为每笔实际扣量为正的普通单保留团队、票号、原期、成交单价、
原 Choice.key 和未退单位数。独立调用时调用者负责票号唯一和通道分流；Budget 不查重。
`Budget.reverse(job)` 仅在已启用且工具匹配时调用，返回 `(最终 Choice, 本次退回额度)`，失败额度为 0。

1. 先依 B1、L7 比期并处理换期。迟到优先，不查询引用。
2. 从 job.notes 的 `of` 取原票号，按本团队精确查找，不 strip。缺失、非字符串、查无可退原单、
   原单已全退或不在请求期及其紧邻上期，一律 `Choice(False, "unavailable")`。
   拒单、零扣费单和冲正单本身都不是可退原单。
3. job.units 是要退的原始单位数，超过仍可退单位时整笔 `Choice(False, "excess", 原 key)`，
   不部分执行。否则减去对应单位，返回 `Choice(True, "reversed", 原 key)` 和
   `job.units × 原成交单价`，按 B3 入账。原单后续可继续退剩余部分，跨期不重置未退数。

冲正无须原工具仍获准；原单来自默认 sample 时原 key 就是 None。所有失败均不退量、不消耗未退数。
