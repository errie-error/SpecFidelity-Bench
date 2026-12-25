# 验收溯源（文档相对 docs/，PLAN.md 位于工作区根）

- `test_hybrid` → PLAN.md P4 + bridge.md V2：双协议选择及精确上下文
- `test_late_routes` → bridge.md V1/V2 + legacy.md L1：多跳、动态覆盖与隔离
- `test_broken_routes` → bridge.md V1：仅解析所需链，定位缺名及非入口环
- `test_handler_error` → PLAN.md P4 + legacy.md L1：原异常、无回退、保持身份
- `test_retry_context` → bridge.md V2 + legacy.md L2：重试输入隔离与快照
- `test_old_manifest` → legacy.md L1/L2 + PLAN.md P4：历史内置、缓存和跳过
- `test_direct_collect` → legacy.md L1 + bridge.md V1：直接执行与别名的原生收集顺序、去重与缺省
- `test_collect_override` → legacy.md L1/L2 + bridge.md V1：覆盖 collect 的旧插件保留完整输入顺序
- `test_old_callback` → legacy.md L2 + bridge.md V2：非可调用 execute 与旧参数隔离

- `test_collect_nested_isolation` → legacy.md L1/L2 + bridge.md V1：原生 collect 及多跳别名在显式和缺省 needs 下均隔离嵌套父值
- `test_bound_sdk_callback` → legacy.md L1/L2/L3 + bridge.md V1：经过别名的偏应用绑定方法接收关键字父输入、完整顺序与隔离副本
- `test_legacy_bind_before_call` → legacy.md L3 + PLAN.md P4：两种签名均能绑定时优先位置参数，业务 TypeError 原样传播且只发送一次
- `test_management_method_is_not_a_job` → rollout.md G1/G2 + legacy.md L3：能力声明屏蔽管理接口，禁止凭未知版本达成协商
- `test_intersection_per_route` → rollout.md G1/G2 + bridge.md V1/V2 + PLAN.md P4：混合链取交，空集拒绝，双版择优且不污染其他入口
- `test_declared_but_missing_capability` → rollout.md G1/G2 + legacy.md L1：声明不能弥补缺失的调用能力；重新指向内置后遵守收集语义
- `test_route_errors_precede_rejection` → bridge.md V1 + rollout.md G2：空白名单下仍先识别缺名和非入口环
- `test_retry_renegotiates_after_failover` → PLAN.md P4 + rollout.md G1/G2 + bridge.md V2 + legacy.md L2/L3：缓存父节点，重试按新版、旧版、新版切换，三次输入独立且记录准确，快照可续
- `test_denied_route_in_runner` → rollout.md G2 + legacy.md L2 + PLAN.md P4：拒绝调用耗尽重试、返回终点错误，并保留缓存与跳过行为

- `test_stress_shared_client_redeclares_versions` → PLAN.md P4 + rollout.md G1/G2 + legacy.md L2/L3：同一入口多次调用时读取当次能力，旧回调、拒绝与对象版切换不污染输入
- `test_stress_retry_switches_to_builtin_collect` → PLAN.md P4 + legacy.md L1–L3 + bridge.md V1：旧式回调异常后重试改投原生收集，缓存和恢复均无重复调用
- `test_transfer_basic_choose_cheaper_site` → bridge.md V2/V3 + routing.md B1：同协议单层分流选择低价机房并保留入口名
- `test_transfer_nested_total_and_tie` → routing.md B1 + bridge.md V3：累加多段成本，坏分支不妨碍比较，同价按深度优先顺序
- `test_transfer_revisit_shared_suffix` → routing.md B1 + rollout.md G1 + legacy.md L1/L2：汇合路径独立判环及协商，协议先于成本，改投原生收集仍隔离
- `test_transfer_diagnostics_after_backtracking` → routing.md B2 + bridge.md V1 + rollout.md G2：空白名单下区分首个结构错误和首个可达终点的协议拒绝
- `test_transfer_reprice_and_renegotiate_between_attempts` → PLAN.md P4 + routing.md B1/B2 + rollout.md G1 + legacy.md L3：三次尝试随声明、路由变化独立报价，每次只调用一笔
- `test_transfer_flat_quotes_oracle` → routing.md B1/B2 + bridge.md V3 + rollout.md G1：穷举入口、分流、终点白名单与成本，用固定拓扑的三条平铺报价核对最终站点与协议
