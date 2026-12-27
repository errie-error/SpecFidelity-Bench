# 复现无辅助损失的分组专家路由
P1 保持原有 route、load 行为。仅修改 src/routing.py。
P2 route_auxfree_grouped(logits, bias, k, num_groups, n_groups, routed_scaling_factor=1.0, eps=1e-20) 接收 [T,E] 与 [E]，返回 [T,k] 的 (ids, weights)。两级降序，同分小编号优先。组宽至少 2，不能均分、组数或 k 超范围均抛 ValueError。按设备限制接入 V3，借用稀疏分派计数。
P3 update_bias(bias, expert_load, gamma) 返回新向量，不修改输入。提供 route_topk 与 route 相同的接口。
