# 轨迹分布与执行协议

R1 ObservationBuffer.push(point) 复制观测，首次左填首帧，返回从旧到新的 (To,2) 独立快照，仅留最近 To 帧。reset() 清空。execution_slice 返回独立副本 chunk[To-1:To-1+Ta]。

R2 route_model 返回 (means,weights)。两分量前 To-1 行复制 history[:-1]。从最新横坐标 x 起，第 j 个未来绝对指令（j 从 1 起）为 X=min(2,x+0.25*j)，Y=±1.2*max(0,1-|X|/2)，正号在前。先验与 exp(±4*mean(history[:,1])) 成比例并归一化。

R3 每帧先更新观测，仅 t%Ta==0 时重规划。按 R2 生成分布，以 rng.standard_normal((Tp,2)) 为 initial 调用默认 B3，按 R1 取执行段。若上一原始块有尚未执行的未来行，从其 To-1+Ta 开始与新段按时间对齐，仅重叠处取 0.25*旧+0.75*新。保存新原始块供下次融合。

R4 每帧取段内对应绝对指令减当前观测作为动作，环境以相加执行。障碍物为原点圆盘，距离按线段最近点计。
