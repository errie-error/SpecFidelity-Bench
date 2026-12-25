# 隐藏验收与条款对应

- `test_snapshot` → docs/lanes.md C1–C2：补全权重、快照隔离和原路由规范化。
- `test_lane_validation` → docs/lanes.md C1：规范模型、供应商及倍率。
- `test_stable_promotion` → PLAN.md P1–P3、docs/lanes.md C3：别名、稳定前移及隔离。
- `test_bucket_partition` → docs/buckets.md Q1–Q2、docs/incident_118.md T2：专线与共享桶分离；两租户同配 chat 专线，各自可耗尽全部容量，随后分别拒绝。
- `test_weighted_wait` → docs/buckets.md Q1–Q2：加权、取整、回填和不可能请求。
- `test_request_to_jsonl` → PLAN.md P2、docs/lanes.md C2–C3、docs/buckets.md Q1–Q2、docs/journal.md J1：再导入、回退、同桶拒绝和双出口。
- `test_failed_attempts_still_charged` → PLAN.md P2、docs/lanes.md C3、docs/buckets.md Q1、docs/journal.md J1：失败不退款。
- `test_no_lanes` → PLAN.md P2–P3、docs/lanes.md C2、docs/journal.md J1：旧配置、未知模型与新增字段。

- `test_exact_tenant_routing` → docs/incident_118.md T1、docs/lanes.md C1–C3、PLAN.md P3：快照重载保留含空白的独立租户与不同首选，不折叠大小写。
- `test_exact_tenant_buckets` → docs/incident_118.md T1–T2、docs/buckets.md Q1–Q2、docs/lanes.md C1、docs/journal.md J1、PLAN.md P2：零回填下两租户分别耗尽单位倍率专线，普通桶不受影响，日志保留原租户。
- `test_fallback_journal_format` → docs/journal.md J1、docs/lanes.md C1、C3、PLAN.md P2：回退后仍记计划首选，逐字核对非 ASCII、键序和行尾。
- `test_batch_validation_before_quota` → docs/batches.md B1–B3、PLAN.md P4：按原入口顺序校验整批，后项错误优先于额度，不留预占或批次，成功后重复键优先拒绝。
- `test_atomic_mixed_bucket_wait` → docs/buckets.md Q1–Q3、docs/batches.md B2–B3、docs/journal.md J2：合并别名与共享桶需求，取最长等待或 None，拒绝不占其他桶、不写记录，可同键重试至成功。
- `test_pending_refill_ceiling` → PLAN.md P4、docs/buckets.md Q2–Q4：排队期间在线和新批次都不能侵占预留量，结算后相同请求可重新获得有限等待时间。
- `test_settle_after_idle_interval` → docs/buckets.md Q3–Q4、docs/journal.md J2：长时间空闲后仍按旧上限回填，再结算；两模型共享桶审计同余额，下一秒按新空间回填。
- `test_cancel_one_of_two_holds` → docs/batches.md B1–B3、docs/buckets.md Q4、docs/journal.md J2：精确批次键各自占用两个桶，撤销仅释放对应部分且回放不再释放，另一批继续发送。
- `test_partial_batch_settlement` → PLAN.md P2/P4、docs/lanes.md C2–C3、docs/batches.md B3、docs/buckets.md Q4、docs/journal.md J2：快照重载、首选回退、流式计费与最终失败，释放跨桶尾部但不退失败项，逐行对账并再用在线请求查余额。
- `test_detached_terminal_replay` → docs/batches.md B1–B3、docs/incident_118.md T1、docs/journal.md J2：忽略项内租户，排队和嵌套回执隔离，多次回放不重发、不重扣、不重记。
- `test_batch_namespace_and_lane_choice` → docs/batches.md B1、docs/incident_118.md T1–T2、docs/lanes.md C3、docs/journal.md J2：同名批次跨实例和精确租户隔离，按各自专线选择首选与倍率，单位权重不挤占旧桶。
