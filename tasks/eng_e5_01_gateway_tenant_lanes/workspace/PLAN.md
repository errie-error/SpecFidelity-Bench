# 租户专线上线
P1 保持 Gateway.handle、resolve、Limiter.take、Journal 的调用方式。配置、路由、限流既由网关调用，也须能独立使用。
租户匹配及隔离按 docs/incident_118.md 的生产修复口径。
P2 先解析别名和专线，再用规范模型扣一次额度，再按已有策略发送并写一条审计。
降级不追加扣费，上游失败也不退费。限流不发请求。无效请求、未知模型仍不写日志。
P3 未命中规则保留默认路由、额度及响应行为；旧租户也升级审计字段。

P4 离线调度器与在线请求复用同一 Gateway。新增 `src.router.reserve_batch` 和
`src.router.finish_batch`，签名和生命周期见 docs/batches.md。批次沿用 P1–P3 的解析、
尝试顺序和失败计费；只把逐项准入改为整批预占、执行后统一结算（docs/buckets.md Q3–Q4），
相应审计以 docs/journal.md J2 为准。预占也会影响在线准入。
单进程串行调用，无重入，时间为非递减整数秒，运行中配置不变，send 遵守原协议且不抛异常。
