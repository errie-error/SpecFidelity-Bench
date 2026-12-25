# 验收溯源

- `test_config`：PLAN.md P1 配置边界
- `test_revisions`：docs/stream.md S1–2 + docs/archive.md B1 修订与时序
- `test_boundary`：docs/stream.md S1–2 + docs/archive.md B1 跨指标封窗和跳窗
- `test_validation`：docs/stream.md S1 + docs/archive.md B1 校验顺序与幂等关闭
- `test_raw_summary`：docs/archive.md B1–2 + docs/stream.md S2 批内排序、原值摘要
- `test_dashboard`：PLAN.md P2 + docs/dashboard.md D1–2 + docs/precision.md F1–2 + docs/archive.md B1–2 读写、舍入、隔离和快照
- `test_isolation`：PLAN.md P3 + docs/stream.md S2 + docs/archive.md B1–2 隔离与修订计数
- `test_disabled`：PLAN.md P1 + docs/dashboard.md D1 兼容追加与原报表

- `test_round_after_mean`：PLAN.md P4 + docs/stream.md S2 + docs/archive.md B1–2 + docs/dashboard.md D1–2 + docs/precision.md F1–2 区分原值均值与展示值均值，验证半偶舍入和原值隔离
- `test_lateness_contract`：PLAN.md P1、P5 + docs/corrections.md C1 + docs/archive.md B4 + docs/dashboard.md D3，校验顺序、零宽度限制、未启用时无发布流水或展示新字段
- `test_late_gap_order`：docs/stream.md S2–3 + docs/archive.md B3–4，按窗口号包含回补下界和跳窗，区分发布时间与生效顺序
- `test_correction_atomicity`：docs/stream.md S1、S3 + docs/corrections.md C1–3，空批、未开窗、越界和错误校验优先级，整批失败不改变尾部与发布记录
- `test_coalesced_republication`：docs/corrections.md C3 + docs/archive.md B1、B3–4，多窗重写合并为按窗升序的最终发布，净零变更及重试不增版，尾部关闭才入档
- `test_empty_tail_keeps_horizon`：docs/stream.md S3 + docs/corrections.md C2 + docs/archive.md B3–4，撤空不移动回补范围，历史仍归档，跳过和关闭空尾不发布
- `test_retract_restore_snapshot`：PLAN.md P2 + docs/archive.md B3–4 + docs/dashboard.md D3 + docs/precision.md F3，撤空清除生效批次、恢复续号，快照回退原值并移除已撤指标
- `test_raw_republication_precision`：PLAN.md P2–4 + docs/dashboard.md D2–3 + docs/precision.md F1–3 + docs/archive.md B4，展示值相同仍按原值再发布并重算均值；报表、流水和各 run 隔离

- `test_stress_gap_retract_reopen`：docs/stream.md S3 + docs/corrections.md C2–3 + docs/archive.md B3–4 + PLAN.md P2，撤空尾部、回填跳窗、旧窗恢复续号与推进后按范围拒绝，快照保留最大步原值
- `test_stress_net_zero_and_raw_mean`：docs/corrections.md C3 + docs/precision.md F1–3 + docs/archive.md B3–4，净零批不增版，显示相同的原值变化重算均值，空尾跨窗不发布
- `test_transfer_basic_to_gap`：PLAN.md P3、P6 + docs/corrections.md C4 + docs/moves.md M2，裁剪键后移入跳窗，原窗撤空，调用数据和尾部不变
- `test_transfer_cycle_snapshot`：docs/moves.md M2 + docs/archive.md B3–4 + docs/dashboard.md D3 + docs/precision.md F1–3 + PLAN.md P2–3，封窗与尾部轮换原值，重试因源值失配失败，流水、均值和最终快照一致
- `test_transfer_guards_and_precedence`：docs/corrections.md C1–2、C4 + docs/stream.md S1、S3 + docs/moves.md M1–2，目标及源校验先于范围、覆盖仍查范围，按批前原值核对，失败无部分写入
- `test_transfer_shadowed_sources_and_refill`：docs/moves.md M1–2 + docs/corrections.md C3 + docs/archive.md B4，被覆盖迁移不腾空也不校对源点，回填和撤回按净结果发布，原地迁移不增版
- `test_transfer_partial_permutations`：docs/moves.md M2 + docs/archive.md B3–4，穷举三点一空位，以可扩展为排列判定合法性，核对各窗净版本与生效序列，拒绝重复取源
