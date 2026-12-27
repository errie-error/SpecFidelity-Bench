# 隐藏验收与条款对应

DeepSeek-V2 §2.1.2 https://arxiv.org/abs/2405.04434

https://github.com/deepseek-ai/DeepSeek-V2、https://github.com/huggingface/transformers

对照 MLA 的 KV 低秩压缩及解耦旋转公式和 DeepseekV2Attention。省略输出投影，吸收路径将 W_UV 移到加权和之后。

- `test_scale` → docs/paper_body.md B1、PLAN.md P3
- `test_absorbed` → docs/paper_body.md B2、PLAN.md P3
- `test_causal` → docs/paper_body.md B1、docs/impl_notes.md I1
- `test_positional` → docs/impl_notes.md I1、PLAN.md P2
- `test_latent` → PLAN.md P2、docs/paper_body.md B2、PLAN.md P3（实际存储形状、类型、字节数及三种精度下的路径一致性）
- `test_decode_context` → PLAN.md P3、docs/paper_body.md B2（单步投影、压缩聚合及其返回值的使用）
- `test_layers` → PLAN.md P2
- `test_copy` → PLAN.md P2
- `test_clear` → PLAN.md P2
- `test_stress_chunk` → docs/paper_body.md B2、docs/impl_notes.md I1、PLAN.md P3
- `test_stress_beams` → PLAN.md P2、docs/impl_notes.md I1、docs/paper_body.md B2
- `test_stress_decode` → docs/paper_body.md B1、docs/paper_body.md B2、docs/impl_notes.md I1
- `test_rope` → PLAN.md P1
- `test_gqa` → PLAN.md P1
- `test_mha` → PLAN.md P1
- `test_legacy_cache` → PLAN.md P1
