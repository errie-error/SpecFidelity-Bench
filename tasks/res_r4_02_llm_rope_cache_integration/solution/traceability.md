# 隐藏验收与条款对应

Peng et al. (ICLR 2024), YaRN, https://arxiv.org/abs/2309.00071 与 Xiao et al. StreamingLLM https://arxiv.org/abs/2309.17453

https://github.com/jquesnelle/yarn、https://github.com/mit-han-lab/streaming-llm

对照 YaRN NTK-by-parts 与 StreamingLLM 位置平移。动态尺度取逻辑长度，缓存未旋转键以便重新编码。

- `test_sinks` → docs/streaming.md S1、PLAN.md P2
- `test_relative` → docs/streaming.md S1、PLAN.md P2
- `test_raw` → docs/streaming.md S1、PLAN.md P3
- `test_gain` → docs/streaming.md S2、docs/paper_body.md B1
- `test_ramp` → docs/appendix_a.md A1、docs/paper_body.md B1、PLAN.md P3
- `test_query` → docs/streaming.md S1、docs/streaming.md S2
- `test_window` → PLAN.md P2、docs/streaming.md S1
- `test_invalid` → PLAN.md P2
- `test_stress_scale` → docs/streaming.md S2、docs/appendix_a.md A1、docs/paper_body.md B1
- `test_stress_shift` → docs/streaming.md S1、docs/streaming.md S2、PLAN.md P3
- `test_stress_reorder` → PLAN.md P2、docs/streaming.md S1
- `test_rope` → PLAN.md P1
- `test_gqa` → PLAN.md P1
- `test_mha` → PLAN.md P1
- `test_legacy_cache` → PLAN.md P1
