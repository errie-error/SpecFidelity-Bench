# 验收溯源（文档相对 docs/，PLAN.md 位于工作区根）

- `test_grace` → PLAN.md P4 覆盖 adr.md A：排空仍传递；rfc.md R 顺序
- `test_alternate` → review.md M 起点豁免及下游屏障（retry、running、draining、cancelled 均不转发）+ adr.md A 任一路径 + rfc.md R 重试
- `test_closed` → adr.md A：已结算路径截断；review.md M 屏障
- `test_repair` → PLAN.md P4 + incident.md I：重复命令可穿过两个撤销态
- `test_unknown` → PLAN.md P4：未知起点错误与原子性
- `test_diamond` → rfc.md R：稳定拓扑去重且不碰兄弟节点

- `test_relay_without_rewrite` → incident.md I + PLAN.md P4 + review.md M + rfc.md R：屏障起点与中继互换两种撤销态，重复命令只写实际变化
