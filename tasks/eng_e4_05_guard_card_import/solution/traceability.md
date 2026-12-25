# 隐藏验收与条款

- `test_archive`：docs/archive.md L1、L2：注释、空白、别名、覆盖与槽位。
- `test_legacy_diagnostics`：PLAN.md P4、docs/archive.md L1：单行与装载器错误边界。
- `test_expand`：docs/pack.md V2、V3，docs/archive.md L2：去重后编号与规范往返。
- `test_slot_collision`：docs/pack.md V3、docs/archive.md L2：先验证短包未撤销或改写 g:2，再验证手写同值重发保留首次槽位。
- `test_validate`：PLAN.md P4、docs/pack.md V2：物理行号、严格类型与校验次序。
- `test_atomic_reload`：PLAN.md P4、docs/pack.md V2：错误后保持整张旧表。
- `test_preview_delta`：PLAN.md P4、docs/pack.md V3：预演不安装，差量按最终键比较。

- `test_handwritten_override_keeps_slot`：PLAN.md P4、docs/pack.md V3、docs/archive.md L1、L2：异值手写 N 覆盖包生成的 allow，保留首次槽位并按新值裁决。
- `test_parallel_edits_merge_by_business_item`：docs/merge.md M2、docs/pack.md V3：同基线分批改许可和对象，交换发布顺序及重投均保留两项改动。
- `test_snapshot_shrink_is_scoped`：docs/pack.md V3、V4、docs/merge.md M1、M2：普通短包保留尾号，快照缩短只删除基线中缺失的精确键，重复删除无害。
- `test_recreated_slot_changes_preview_only`：PLAN.md P4.1、docs/archive.md L2、L3：释放后重建移至队尾，预演首命中改变，不计内容更新。
- `test_stale_batch_conflicts_are_atomic`：PLAN.md P4、docs/merge.md M2：投放对象不可拆分，删改双向冲突及并发异值新增均拒绝安装。
- `test_unchanged_baseline_does_not_resurrect`：docs/merge.md M1、M2、docs/archive.md L1：快照归一化后无差异的键保留现场删除和改写。
- `test_snapshot_diagnostics_precede_conflict`：PLAN.md P4.1、docs/merge.md M1、docs/pack.md V2：两侧顺序校验、嵌套错误与外层行号先于冲突，首错停读。
- `test_resume_from_every_export_boundary`：PLAN.md P4.1、docs/archive.md L3、docs/merge.md M2：逐边界导出续传，覆盖、删除、重建后的槽序和值无损，输入不变。
- `test_batch_delta_uses_live_and_normalized_order`：PLAN.md P4、docs/archive.md L2、L3、docs/merge.md M1：幸存键保持现场序，新增按去重后的快照序，删除按原序。
- `test_stress_numbered_tail_reintroduced_by_export`：docs/pack.md V3、V4，docs/archive.md L2、L3：两位编号与前导零键精确区分，短包重复撤销、跨导出恢复尾号。
- `test_stress_interleaved_edits_delete_and_readd`：PLAN.md P4.1，docs/merge.md M2，docs/archive.md L3：多键交叉改项并删后重建，核对首命中与差量。
- `test_transfer_basic_sync_preview_and_install`：PLAN.md P4.2，docs/order.md O1：纯离线换序改变首命中，预演不安装且不算更新。
- `test_transfer_opposite_ends_and_retarget`：docs/merge.md M2，docs/order.md O1：按最终对象裁决，现场和发布分别换序，重投保留两边顺序与许可。
- `test_transfer_global_slot_tie_after_pack_shrink`：docs/pack.md V4，docs/archive.md L3，docs/order.md O2：短包删除后新增卡阻挡旧卡，跨对象按兼容槽位决胜并可续传。
- `test_transfer_priority_cycles_and_error_precedence`：PLAN.md P4.1、P4.2，docs/merge.md M1、M2，docs/order.md O1、O2：快照和内容优先，双新增反序、间接环原子拒绝，改派解除环。
- `test_transfer_all_small_priority_merges`：docs/order.md O1、O2：枚举两侧各含一个独有键的所有四键顺序，以整表穷举验证可行性和稳定决胜。
