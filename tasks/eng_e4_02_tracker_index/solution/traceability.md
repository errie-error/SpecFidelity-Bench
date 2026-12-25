# 验收溯源

- `test_upgrade`：PLAN.md P1 + docs/layout.md V1 全局下标、空组
- `test_rebuild`：docs/layout.md V2 + docs/legacy.md L2 + PLAN.md P1 修复回退
- `test_resurrection`：PLAN.md P2 + docs/legacy.md L2 + docs/layout.md V1 删除复活与新下标
- `test_versions`：PLAN.md P1 + docs/layout.md V1 读写严格整数版本、越界与缺失字段
- `test_isolation`：docs/legacy.md L1 + PLAN.md P2 读写隔离
- `test_prune`：docs/legacy.md L1–2 + PLAN.md P2 仅当前文件触发墓碑
- `test_roundtrip`：docs/legacy.md L1–2 + docs/layout.md V2 + PLAN.md P1 无损重复

- `test_lookup_work`：PLAN.md P2–3 + docs/legacy.md L1–2 固定有效键，比较覆盖历史增长前后命中和未命中的指令量及键比较次数
- `test_corrupt_heads`：docs/layout.md V1–2 + docs/legacy.md L2 + PLAN.md P1 非映射或错误下标不参与恢复
- `test_change_feed`：docs/layout.md V2–3 + docs/legacy.md L1、L3，恢复后按末次触及位置返回隔离的完整行，包含重复和无前身墓碑
- `test_cursor_boundary`：docs/layout.md V3 + docs/legacy.md L2，拒绝非法游标，末端游标能读取新增的空路径行
- `test_branch_ancestry`：PLAN.md P1 + docs/merge.md M1，先解码再检查双方完整前缀，不能仅比较活跃视图
- `test_merge_history_and_retry`：PLAN.md P4 + docs/layout.md V1–3 + docs/merge.md M1–3，混合版本回并保留接纳键交错历史、重排全局下标，回退重试幂等，新基线允许复活
- `test_prune_vs_remote`：PLAN.md P2、P4 + docs/legacy.md L3 + docs/merge.md M2，清理产生的本地墓碑在重载后仍阻止离线覆盖
- `test_tombstone_winners`：docs/legacy.md L2–3 + docs/merge.md M2–3，远端删除胜出、双删保留本地、相同末行不重放、无前身删除保留空组
- `test_atomic_branch_conflict`：PLAN.md P4 + docs/legacy.md L3 + docs/merge.md M1–3，回写原值仍算触及，扩展字段冲突不产生部分写入，修正后可重试

- `test_stress_rebase_after_mixed_winners`：docs/merge.md M1–3 + docs/layout.md V1–3，交错双向删除与复活，降级重试不重放，换基线后摘要位置正确
- `test_stress_late_conflict_then_repair`：PLAN.md P4 + docs/legacy.md L1、L3 + docs/merge.md M2–3，末键冲突不落盘，修复后完整导入并隔离墓碑字段
- `test_transfer_basic_disjoint_fields`：PLAN.md P5 + docs/fields.md F1–2 + docs/layout.md V4，显式关闭仍冲突，开启后同一对象的独立标注合并并留痕
- `test_transfer_interleaved_audit_and_retry`：docs/merge.md M1–3 + docs/fields.md F1–2 + docs/layout.md V1–4，按真实末次位置插入归并行，跨键交错、墓碑和两版重载重试均一致
- `test_transfer_atomic_identity_and_structure`：PLAN.md P4–5 + docs/fields.md F1–2 + docs/merge.md M2，缺失或已删基线、身份变化、数组及删改冲突回滚整批，墓碑仍优先
- `test_transfer_new_objects_and_null`：docs/fields.md F2 + docs/layout.md V4，新增对象递归，缺失、删字段、显式 null 不混淆，重试不增行
- `test_transfer_leaf_edit_matrix`：docs/fields.md F2 + docs/layout.md V4，穷举双叶编辑集合，对照冲突、跳过、原样回放及附加归并行四种结果
