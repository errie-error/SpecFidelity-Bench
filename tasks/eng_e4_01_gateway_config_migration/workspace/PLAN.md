# 配置发布
P1 调整 config.load 和 dump，增加 P3 的离线入口，Settings 结构不变。配置输入为 JSON 对象或 None。
缺 version 或整数 1 走旧版，整数 2 仅用新版字段，其他版本抛 ValueError("version")，布尔不算整数。
P2 不修改输入，导出与运行态隔离。任何合法快照都要可反复导出、加载，保持行为和规范导出结果稳定。
P3 运维工具调用 `src.config.migrate(raw, redirects)`，返回可发布的 v2 字典，不是 Settings。
先按 P1 原样加载（包括原异常），再按 docs/redirects.md 合并单独交付的下线清单。
清单不是配置字段；快照中的同名未知字段仍忽略。P2 同样适用于迁移，包括失败时不得改写任一输入。
P4 `migrate(raw, redirects, *, choices=None)` 可在同一批下线中安排候选接管，见 docs/handoffs.md。仍先按 P3 加载快照；候选与固定指向合并后才做路径判定。省略、None 或空对象沿用原行为。P2 和 R4 的重放要求覆盖相同的两份清单，`choices` 也不是配置字段。
