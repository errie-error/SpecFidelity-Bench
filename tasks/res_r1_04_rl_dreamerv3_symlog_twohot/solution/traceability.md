# 隐藏验收与条款对应

Hafner et al., DreamerV3 v1 (2023, symlog 空间 255 个等距支撑点) https://arxiv.org/abs/2301.04104v1

https://github.com/danijar/dreamerv3

正文的 symlog 双热预测对应标量头，附录 B 与 dreamerv3/rssm.py 的 OneHot 混合及 dyn、rep 两项对应。此处只比较前向值。

- `test_interpolation` → docs/paper_body.md B1
- `test_hits` → docs/paper_body.md B1
- `test_support_hits` → docs/paper_body.md B1、docs/paper_body.md B2
- `test_tails` → docs/paper_body.md B1
- `test_defaults` → docs/paper_body.md B2
- `test_decode` → docs/paper_body.md B2、PLAN.md P1
- `test_mix` → docs/appendix_b.md A1
- `test_uniform` → docs/appendix_b.md A1
- `test_floor` → docs/appendix_b.md A2
- `test_weights` → PLAN.md P1、docs/appendix_b.md A2
- `test_extreme` → PLAN.md P1、docs/appendix_b.md A2
- `test_inverse` → docs/paper_body.md B1、PLAN.md P9
- `test_legacy` → PLAN.md P9
