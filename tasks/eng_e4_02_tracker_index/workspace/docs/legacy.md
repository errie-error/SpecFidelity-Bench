L1. v1 为按到达顺序的 JSON 数组。每行有 run（任意字符串）、step（非负整数）、path（字符串或 null），
可带任意额外 JSON 字段。history(run) 按原顺序含重复、覆盖、删除与扩展字段。所有写入与读出隔离嵌套数据。
L2. 同一 (run,step) 最后到达者生效；仅 null 代表删除，不回退。lookup 缺失返回 None。
active 按数值 step 升序，latest 取最大有效步或 None。旧 artifact 被清理时不得误删同一步的替代品。
L3. 同步时，写过就算触及该键，即使最终又写回原值。path 为 null 的行是墓碑，
包括对不存在的步执行 remove 及 prune 追加的删除。墓碑在查询中不可见，但仍是携带完整扩展字段的写入；
与从未触及不同。后续非 null 写入可使该键复活。
