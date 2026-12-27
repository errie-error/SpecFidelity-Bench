# 隐藏验收与条款对应

Zhang et al. (NeurIPS 2023), H2O https://arxiv.org/abs/2306.14048 与 Xiao et al. StreamingLLM https://arxiv.org/abs/2309.17453

https://github.com/FMInference/H2O、https://github.com/mit-han-lab/streaming-llm

对照 H2O 动态重击者淘汰和 StreamingLLM StartRecentKVCache。衰减、平局与单流 API 按本地勘误。

- `test_sink` → PLAN.md P2、docs/errata.md E1
- `test_oldest` → docs/errata.md E1、PLAN.md P2
- `test_recent` → docs/paper_body.md B1、docs/errata.md E1
- `test_decay` → docs/errata.md E2、PLAN.md P2
- `test_order` → PLAN.md P3、docs/errata.md E1（含空缓存 KeyError）
- `test_aligned` → docs/errata.md E2、PLAN.md P3
- `test_copies` → PLAN.md P3
- `test_no_recent` → docs/paper_body.md B1、docs/errata.md E2
- `test_budget` → PLAN.md P2
- `test_shape` → PLAN.md P3
- `test_legacy_cache` → PLAN.md P1
