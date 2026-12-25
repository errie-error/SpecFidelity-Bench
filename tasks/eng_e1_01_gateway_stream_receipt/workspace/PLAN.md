# 账单对账
P1 在 billing.quote(inputs, events) 实现，沿用 Receipt 字段并让 render 生效。非流式行为不变。
P2 只结算第一条 done 之前的事件，遇到它立即停止读取；无 done 就结算到流结束。
按 docs/pricing.md 换算费用。生成量结合 events.md 和 issue_73.md 核算，缓存采样以 docs/incident_91.md 的对账结论为准。
