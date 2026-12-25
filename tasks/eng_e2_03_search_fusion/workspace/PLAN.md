# v4 冻结单
P1 同一条款优先级 PLAN v4 > docs/adr.md v3 > docs/review.md v2 > docs/rfc.md v1，未改项继承。保留 fuse(lexical, coverage, quality) 和 score(index, passage, query)。
P2 高覆盖档从 0.5 起（含），此档相关性中词法权重改为 60%。低档按 ADR。
P3 最终数值输出及独立调用边界以本单附件 docs/rollout.md（同属 v4）为准。BM25、候选、过滤与排序机制不变。
