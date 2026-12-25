# 审计消费
J1 rows 和 JSON Lines export 每行在原 time、tenant、model（规范名）、left（扣后余额）、
status（最后上游状态或本地 429）、attempts（按序 [供应商,状态] 数组，本地拒绝为空）外，
仅增加 first（计划首选，即使未发送）与 charged（见额度服务）。保持写入顺序与原序列化格式（json.dumps 使用 ensure_ascii=False、sort_keys=True，其余默认，每条记录含末尾换行）。

J2 J1 是在线格式。批次仅在首次执行结算时按发送顺序为每个已发送项追加一行，
在 J1 基础上再加 `batch_id` 原值。time 为完成时刻，charged 为本项实际扣量，
left 为 Q4 **整批结算后**本桶的可用余额（同桶各行相同，含尾部释放）。
单项状态和尝试仍按 J1，过滤、summary 和导出一并包含这些行。预占（含拒绝）、
撤销、未发送尾部、重复调用及批次接口错误均不产生访问记录。
