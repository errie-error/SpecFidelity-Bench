# 分窗发布计划
P1. parse(options) 在原校验后解析 window，Settings 增加同名字段，默认 0；仅接受非负 int（拒绝 bool），
非法抛 ValueError("window")。0 保留旧行为，包括重复点、乱序追加、仅 close 归档、原报表结构。
P2. 正宽度遵循 docs/stream.md → docs/archive.md → docs/dashboard.md。各 run 完全独立。
Tracker.report 和 render 必须同步；Tracker.finish 仍按每指标最大步的原始值写快照，不受展示设置影响。
P3. 不修改调用者数据，pending、batches、摘要和报表均返回隔离副本。数值输入限绝对值不超过 1e9。

P4. 仪表盘上线需按 docs/precision.md 的对账规则处理精度；以 docs/archive.md
的已提交批次为历史数据源，不得让展示配置反向改变归档及最终快照。

P5. 解析 window 后再解析 lateness（Settings 同名字段，默认 0），为可回补的历史窗口数。
只接受非负严格 int，且 window=0 时只能为 0，否则抛 ValueError("lateness")。
lateness=0 保留 P1–4 与原 S2、B1–2、D1–2 的全部行为。正值启用回补：
按 docs/stream.md S3 判断窗口范围，docs/corrections.md 规定批量更正，
docs/archive.md B3–4 与 docs/dashboard.md D3 分别覆盖旧版提交顺序和展示字段限制。
所有新接口同样遵循 P2–4 的隔离、原值和快照约定。

P6. P5 的同一张更正单还可含 docs/corrections.md C4 的迁移项。此时按 docs/moves.md
裁决整批，继续沿用 S3 的窗口范围、B3–4 的再发布和 D3 的展示规则；无迁移项时 C1–3 不变。
