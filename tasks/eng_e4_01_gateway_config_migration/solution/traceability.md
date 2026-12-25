# 隐藏验收与条款对应

- `test_canonical_dump` → PLAN.md P1、docs/legacy.md L1、docs/catalog.md C3：双入口规范输出。
- `test_version_gate` → PLAN.md P1：精确版本类型与错误。
- `test_v2_only` → PLAN.md P1、docs/catalog.md C1–C2：忽略旧字段、默认与规范化。
- `test_fixed_point` → PLAN.md P2、docs/legacy.md L1、docs/catalog.md C1/C3：含空路由与内置配置。
- `test_reject_bad_catalog` → docs/catalog.md C1–C2：双向检查别名与模型 ID 冲突（含先声明别名 b、后声明 ID b）、重复名称、必填、数组及额度校验。
- `test_old_runtime` → docs/legacy.md L1–L2：旧链回退、共享桶、零速率和原异常。
- `test_detached_snapshot` → PLAN.md P2、docs/catalog.md C3：无共享可变数据。

- `test_empty_provider_chain` → docs/catalog.md C1–C2：单条记录不能使用空供应商链。
- `test_same_record_alias_collision` → docs/catalog.md C1–C2：同条记录去空白后，别名不得等于自身 ID。
- `test_catalog_limit_domain` → docs/catalog.md C2、docs/legacy.md L1：额度对象、严格整数及范围约束。
- `test_catalog_container_and_names` → PLAN.md P1、docs/catalog.md C1–C2：新版不得回落到旧路由，必填字段、容器与名称错误必须抛 ValueError。
- `test_convergent_archive_replay` → PLAN.md P2–P3、docs/redirects.md R1–R4、docs/catalog.md C3：跨机房分叉经旧别名汇合，保留最早槽位、平铺名称和零回填；反序、重放、改写输出均不损坏来源。
- `test_migration_live_traffic` → docs/legacy.md L2、docs/redirects.md R2–R4：v1 导出后再下线两级模型，逐请求对比响应及审计，除规范名外回退、限流、回填均不变。
- `test_terminal_conflicts_even_equal_routes` → PLAN.md P2、docs/redirects.md R1–R2：不能覆盖存量别名或忽略同源分支，终点不同即冲突，失败不修改输入。
- `test_unreachable_or_cyclic_history` → docs/redirects.md R2：拒绝悬空、孤立环、经原别名成环及另有出路的环。
- `test_retired_chain_order` → docs/legacy.md L2、docs/redirects.md R3：逐个下线模型验证完整有序链，不放过首选相同的回退差异。
- `test_v1_key_collisions_before_merge` → docs/legacy.md L1、docs/redirects.md R1/R4：按旧导入器归并同键后再迁移，历史别名跟随最终路由，未知字段忽略。
- `test_migration_input_boundary` → PLAN.md P1–P3、docs/redirects.md R1、docs/catalog.md C2：旧配置错误优先、清单结构与名称校验、快照内同名字段无效，空清单等价于规范导出。

- `test_stress_overlapping_archive_diamonds` → docs/redirects.md R1–R4、docs/catalog.md C1–C3：多层分叉叠加存量别名与重复边，反序重放保留槽位和零回填。
- `test_stress_two_release_slot_inheritance` → docs/legacy.md L1、docs/redirects.md R2–R4：同键覆盖归一后两次发布和一次合并的目录一致。
- `test_transfer_basic_ranked_retirement` → PLAN.md P4、docs/handoffs.md H1/H3、docs/redirects.md R4：候选别名优先，退役模型让出槽位，空选择表与旧调用一致。
- `test_transfer_total_cost_beats_first_fit` → PLAN.md P2/P4、docs/handoffs.md H1–H3、docs/redirects.md R2/R4：不同中转指向同一终点共享名额，首源退让代价更低；无效选项占下标，输入隔离且可重放。
- `test_transfer_tie_uses_published_ids` → docs/handoffs.md H2–H3、docs/catalog.md C3：平价方案按源名对应的规范 ID 裁决，与录入顺序、中间别名拼写无关。
- `test_transfer_joint_graph_and_rejection` → PLAN.md P2–P4、docs/handoffs.md H1–H2、docs/redirects.md R1–R3：联合补全前向引用，排除环、冲突、回退链差异和超额；格式及无解错误不改输入，快照错误优先。
- `test_transfer_exhaustive_terminal_assignments` → docs/handoffs.md H1–H3、docs/redirects.md R2/R4：对 64 组菜单枚举受固定指向约束的终点配额分配，核对最优目录或无解。
