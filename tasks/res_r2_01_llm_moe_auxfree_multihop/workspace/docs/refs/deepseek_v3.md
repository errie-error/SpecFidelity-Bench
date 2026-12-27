# deepseek v3
V1 s=sigmoid(logits)，选择分 u=s+bias。设备分为组内最高两个 u 之和，专家排序也用 u。输出仅取所选原始 s，乘 routed_scaling_factor / (sum(selected_s)+eps)。
V2 无辅助损失控制器按批修正每个专家，增量为 gamma sign(mean(load)-load)，等于均值时为零。
