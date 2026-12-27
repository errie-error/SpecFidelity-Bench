# 科研题验收要点

复核时先按题面推导预期行为，再对照[规范映射](../reports/research_dependencies.csv)和隐藏用例。下表列出容易被正常样例掩盖的错误。

| 题号 | 验收边界 | 回归用例 |
|---|---|---|
| R1/01 | 整组优势为零时跳过概率比计算，保留 KL 项 | `test_constant` |
| R1/03 | 返回数组与输入不共享内存 | `test_inputs` |
| R1/05 | 同形复数数组和包含复数的 object 数组均触发 `ValueError` | `test_invalid` |
| R2/01 | 组宽为 3 时区分前两名求和与全组求和 | `test_group_sum` |
| R3/01 | 常数组均值存在舍入误差时，优势仍应精确归零 | `test_finite` |
| R3/02 | 空缓存读取抛出 `KeyError` | `test_order` |
| R4/01 | 分别验证低精度缓存的类型、字节占用和注意力计算精度 | `test_latent`、`test_decode_context` |
| R4/04 | 循环缓冲区覆盖后，优先级仍按物理槽位排列 | `test_stress_ring` |
| R5/01 | 草稿回调复用同一缓冲区时保留每步的概率快照 | `test_reused_buffer` |
| R5/02 | 旋转轨迹端点按一维整数数组选取 | `test_stress_rotations` |
| R5/04 | 极端 logits 下的数值稳定性及保存后续跑的一致性 | `test_extreme`、`test_resume` |
| R5/05 | 规划方向在同一回合保持一致，重置时解锁 | `test_route_commitment` |
