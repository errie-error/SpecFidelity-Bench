# 离线调度器协议

B1 每个 Gateway 实例独立，批次键为 (tenant, batch_id)。两者保证为非空字符串，
按 incident_118.md T1 精确匹配。进程内保留已完成批次供调度器重试，不要求持久化。
以下均返回字典，调用方修改输入或返回的嵌套数据不能影响排队内容、回放或日志。

B2 `reserve_batch(gateway, tenant, batch_id, items, now)`：

- 键已预占或已完成（含撤销）直接返回 `{"status":409,"error":"duplicate_batch"}`。
- items 为非空数组，按序逐项校验。每项为对象，含与 `Gateway.handle` 相同的
  model、prompt、可选 units，租户统一取参数，其他字段忽略。数组、对象格式不符按
  `{"status":400,"error":"bad_request"}`；其余错误按 handle 的顺序和原响应返回第一个错误。
- 全部校验并解析后，按 buckets.md 整批预占。成功返回 `{"status":202}`，
  不足返回与 handle 相同格式的 429。失败不留新批次、不占用额度，同键可重试。

B3 `finish_batch(gateway, tenant, batch_id, send, now)`：

- 键不存在返回 `{"status":404,"error":"unknown_batch"}`。已完成则原样回放首次完成结果，
  无论这次传入何种 send；不再发送、结算、释放或追加审计。
- 传 `send=None` 表示撤销，全部释放并返回 `{"status":200,"state":"cancelled","results":[]}`。
- 否则按输入顺序发送。**单项走完原回退策略后**才判断成败，遇到首个最终非 2xx 即停止。
  返回 `{"status":200,"state":"settled","results":[...]}`；数组依次包含已发送项
  在 handle 中应得的完整响应（含最终失败项），未发送尾部不占位。外层 200 表示结算完成。
  使用排队时的额度保证，执行不再做在线准入；对账见 buckets.md Q4 及 journal.md J2。
