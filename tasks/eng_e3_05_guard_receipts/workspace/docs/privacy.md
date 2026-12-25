## D1 面板遮盖
拒绝时递归穿过字典与列表。键 strip 后 casefold 等于 author、caption 或以 `_memo` 结尾时，
整项值替换为字符串 `[隐藏]`，保留键原文；其他值不变。允许时保留原文。
快照不修改输入，record 返回和 rows 查询均不能让外部改写历史。
