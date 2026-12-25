# 验收条款映射

- `test_parse_budget` → docs/cache.md C1 + docs/batch.md B1：只解析最终变化

- `test_posting_views` → docs/cache.md C2：旧读者隔离、逐词复用

- `test_reinsert` → docs/batch.md B1 + docs/cache.md C1–C2 + PLAN.md P2：同内容移动与同分顺序

- `test_net_noop` → docs/batch.md B2：相互抵消不发布

- `test_signed_zero_noop` → docs/batch.md B2 + PLAN.md P2：正负零同值不发布，快照按解析后的值比较

- `test_rollback` → docs/batch.md B1：非法变更、解析失败均回滚

- `test_old_snapshot` → docs/batch.md B2 + PLAN.md P2：v1 缺省项、统计与快照

- `test_shrink` → PLAN.md P2 + docs/cache.md C2：缩短正文清理尾片段并更新均长

- `test_iterator_failure_is_atomic` → docs/batch.md B1、B3 + docs/cache.md C2 + PLAN.md P1–P2：部分消费后原异常透传，所有映射、统计和候选回滚。
- `test_swap_rekeys_both_indexes` → docs/relocation.md M1–M2 + docs/cache.md C2 + PLAN.md P2：交换异长正文不解析，逐片改键、保留元组，按最终词频序列复用倒排。
- `test_deleted_source_fans_out_in_old_order` → docs/relocation.md M1–M2 + docs/cache.md C1：同 ID 优先，其余副本共享已删除的首个来源，整篇优先于局部同值。
- `test_partial_edit_retains_equal_slots` → docs/cache.md C1–C2 + PLAN.md P2：编辑后做一次解析，保留同键同值片段和未变逐词映射并清尾。
- `test_only_committed_text_is_a_source` → docs/batch.md B1 + docs/relocation.md M1–M2 + docs/cache.md C1：空正文可迁移，旧代和同批中间态不供给，原文精确匹配且同批未命中逐份解析。
- `test_inflight_readers_pin_on_first_pull` → docs/cache.md C3 + PLAN.md P2–P3：同一时刻创建的两个迭代器在不同版本首读，跨覆盖、删组后各自维持原统计、权限和顺序。
- `test_parse_failure_after_move_rolls_back` → docs/batch.md B1 + docs/cache.md C1–C2 + docs/relocation.md M1：移动后第二份未命中抛错，不发布，重试仍按原始版本复用与计费。
- `test_v1_rotation_import_reopen_and_retire` → PLAN.md P2–P3 + docs/batch.md B1–B2 + docs/relocation.md M1–M2 + docs/cache.md C1：旧快照三方轮换、重开重插、镜像和删组后分别对照全量索引。

- `test_stress_reinsert_mirror_then_retire` → docs/batch.md B1、docs/relocation.md M1–M2、PLAN.md P2：重插使重复正文的最早供给者跨代切换，删除来源仍可提供镜像。
- `test_stress_reader_across_noop_and_local_edits` → docs/batch.md B1–B2、docs/cache.md C1–C3：读者跨空批和多篇局部修改，核对最终解析顺序、同位复用与逐词映射。
- `test_transfer_basic_shift_after_insert` → PLAN.md P4、docs/alignment.md A1–A3、docs/cache.md C1：插入片段后解析一次，同位保留实例、后移共享词元。
- `test_transfer_sacrifice_equal_slot_for_longer_run` → docs/alignment.md A1–A3、docs/relocation.md M1–M2、docs/cache.md C2：同一来源同时供给整篇迁移和局部对齐，放弃同位命中以复用更长序列。
- `test_transfer_distance_then_target_order` → docs/alignment.md A2–A3：最大匹配数相同先比较位移和，再比较新片号和旧片号，禁止交叉。
- `test_transfer_retry_preserves_source_and_reader` → PLAN.md P4、docs/batch.md B1、docs/relocation.md M1–M2、docs/alignment.md A1/A3、docs/cache.md C1/C3：解析失败后重试，整篇优先、重插同 ID 可对齐、新 ID 不跨篇借片，读者和后续默认批不受影响。
- `test_transfer_exhaustive_alignment_identity` → docs/alignment.md A1–A3、docs/cache.md C1：含空序列在内的 225 对小样本按子序列穷举，逐片核对三类对象身份与解析次数。
- `test_transfer_repeated_window_at_limit` → docs/alignment.md A1–A3、PLAN.md P2：96 片窗口内高重复的整体平移，逐片复用且等价于全量建库。
