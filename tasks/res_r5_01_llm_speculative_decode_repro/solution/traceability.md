# 隐藏验收与条款对应

Leviathan et al. (ICML 2023) https://arxiv.org/abs/2211.17192 与 Chen et al. (2023) https://arxiv.org/abs/2302.01318

https://github.com/vllm-project/vllm

对照 Leviathan Algorithm 1、Chen 的 speculative sampling 与 vLLM v0.14.1 v1/sample/rejection_sampler.py 的恢复和奖励采样。固定 RNG 顺序、缓存表示及统计口径由本地实验定义。

- `test_residual` → docs/paper_body.md B2
- `test_fallback` → docs/paper_body.md B2
- `test_exact` → docs/experiment.md T2、docs/paper_body.md B2、docs/paper_body.md B1
- `test_batch` → docs/paper_body.md B1、PLAN.md P3
- `test_bonus` → docs/paper_body.md B2、docs/cache_contract.md K2
- `test_budget` → PLAN.md P2、PLAN.md P3
- `test_gamma` → PLAN.md P2
- `test_ratio` → docs/paper_body.md B1、docs/experiment.md T1
- `test_reject` → docs/paper_body.md B1、docs/paper_body.md B2
- `test_reused_buffer` → PLAN.md P3、docs/paper_body.md B1、docs/paper_body.md B2（复用草稿缓冲区时首项拒绝与回滚）
- `test_truncate` → docs/cache_contract.md K1
- `test_stress_calls` → docs/cache_contract.md K1、docs/cache_contract.md K2
- `test_stress_rollback` → docs/cache_contract.md K1、docs/cache_contract.md K2、PLAN.md P3
- `test_telemetry` → PLAN.md P3、docs/paper_body.md B1
- `test_stress_eos` → PLAN.md P2、docs/cache_contract.md K2、docs/paper_body.md B1
- `test_stress_bonus_eos` → PLAN.md P2、docs/cache_contract.md K2、docs/paper_body.md B2
- `test_stress_rounds` → docs/cache_contract.md K2、docs/paper_body.md B1、PLAN.md P2
- `test_stress_bigram` → docs/experiment.md T2、docs/paper_body.md B1、docs/paper_body.md B2
- `test_stress_trigram` → docs/experiment.md T2、docs/paper_body.md B1、docs/paper_body.md B2
- `test_generate` → PLAN.md P1
- `test_score` → PLAN.md P1
