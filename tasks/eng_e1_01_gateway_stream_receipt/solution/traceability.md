# 隐藏验收与条款对应

- `test_zero_wins` → docs/issue_73.md I1、docs/events.md S2、docs/pricing.md B1：零号、零值及老帧。
- `test_reordered_stream` → docs/issue_73.md I1、docs/events.md S1、docs/pricing.md B1：乱序与跨次隔离。
- `test_high_water_mark` → docs/events.md S3、docs/pricing.md B1–B2、docs/incident_91.md H1：独立缓存事件、最大值与输入封顶。
- `test_no_overread` → PLAN.md P2、docs/pricing.md B1：终止不预取。
- `test_buffered_response` → PLAN.md P1–P2、docs/events.md S1、S3、docs/issue_73.md I1、docs/pricing.md B1–B2、docs/incident_91.md H1–H2：完整账单。
- `test_flat_and_empty` → PLAN.md P1、docs/pricing.md B1：非流式和空账单。

- `test_debug_cache_is_not_a_receipt` → docs/events.md S1、S3、docs/incident_91.md H2、docs/pricing.md B1–B2：嵌套调试值既不兜底也不覆盖；忽略未知事件。
- `test_cache_reconnect_window` → PLAN.md P2、docs/events.md S3、docs/issue_73.md I1、docs/incident_91.md H1–H2、docs/pricing.md B1：同号乱序快照取峰值，独立计算生成量，不读取迟到样本。
