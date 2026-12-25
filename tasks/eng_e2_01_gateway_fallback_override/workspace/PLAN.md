# 上线单 v4
P1 冲突优先级：本 PLAN v4 > 灰度修订 v3.1（docs/rollout_429.md）> ADR-004 v3 > 已合入的 Review v2 > RFC v1；逐条覆盖，未改部分继承。
P2 全链最多四次 send（含首次），灰度修订沿用此总预算。禁止实际等待。
P3 保持 dispatch 和 Outcome 接口；网关审计保留每次尝试，仍按逻辑请求扣一次额度。
