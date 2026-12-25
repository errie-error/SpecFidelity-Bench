# P4 灰度签发
改造 `src.cancel.cancel(graph, states, target)`。逐条覆盖，优先级 PLAN v4 > incident.md v3.1 > adr.md v3 >
review.md v2 > rfc.md v1；未冲突规则继续生效。
运行任务只置 draining，仍立即向下游传递。incident.md I 的重放规则正式生效，
适用范围从点名起点扩至沿途所有接收节点；不取消 review.md M 的屏障检查。未知 target 改为 ValueError("UNKNOWN")，不得更改 states。
