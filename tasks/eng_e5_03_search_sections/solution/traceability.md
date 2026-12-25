# 验收条款映射

- `test_options` → docs/options.md O1–O2：严格类型、校验顺序、未知项

- `test_section_boundaries` → docs/manual.md M1–M2：前言、空节、标签和片号

- `test_literal_markers` → docs/manual.md M1：仅精确行首标记切节

- `test_posting_counts` → docs/relevance.md R1：混合频率、长度与补全

- `test_score_signals` → docs/relevance.md R1–R2 + docs/title_fix.md T1–T2：合并 BM25、正文长度与标题奖励

- `test_ranking_roundtrip` → PLAN.md P1–P2 + docs/options.md O2 + docs/relevance.md R1–R2 + docs/title_fix.md T1–T2：持久化后纯标题命中覆盖率为 1，全局 df=2，融合后加 0.35 再截断

- `test_replace_and_delete` → PLAN.md P2 + docs/relevance.md R1：导入后清除旧标题倒排

- `test_legacy_mode` → PLAN.md P3 + docs/options.md O2：关闭时旧分片与快照

- `test_multiple_title_matches` → docs/title_fix.md T1–T2 + docs/relevance.md R1–R2：两个不同标题词、一个纯正文词、一个未登录词，两个覆盖率分开计。
- `test_unequal_body_length_scores` → docs/manual.md M2 + docs/relevance.md R1–R2 + docs/title_fix.md T1–T2 + PLAN.md P2：同标题异长片按纯正文长度归一化，校验分值和最终顺序。
- `test_diverse_option_requires_sections` → docs/options.md O1–O3 + PLAN.md P4：配置依赖、严格类型、错误优先级及缺新字段时按片返回。
- `test_cross_piece_score_and_lead_tie` → docs/relevance.md R1–R4 + docs/title_fix.md T1–T2 + PLAN.md P4：等分时按查询词顺序选代表，分母含缺词，标题只奖一次，节覆盖率替换片覆盖率但不污染单片评分和统计。
- `test_boundaries_survive_identical_flattened_passages` → docs/manual.md M1–M3 + docs/relevance.md R3 + PLAN.md P2：同名、空标题不能合并；导入后即使片序列相同也要更新节界，跨片证据可使章节达标。
- `test_group_gates_evidence_but_not_bm25` → PLAN.md P2 + docs/relevance.md R1–R4 + docs/selection.md S1–S2：可见词决定门槛，df 和片数仍全局，未过滤时相同摘要择优。
- `test_global_pool_precedes_limit` → docs/selection.md S1–S3 + PLAN.md P2、P4：规范化摘要去重且优先手册数，保留次选，候选顺序与最终排序区分，limit 不影响池。
- `test_best_total_switches_shared_examples` → docs/selection.md S1–S2 + docs/relevance.md R2：两种满额可行组合中选择标题奖励带来更高总分的一种。
- `test_nomination_order_is_first_evidence_not_lead` → docs/relevance.md R3–R4 + docs/selection.md S3 + PLAN.md P2：代表片后到也保留章节首遇次序，最终同分稳定。
- `test_tie_uses_encounter_order_and_integer_utility` → docs/selection.md S2–S3：等总分优先较早提名，近似分在微分桶内按次序破平，输出仍保留原分。
- `test_section_coverage_decides_duplicate_winner` → docs/relevance.md R3–R4 + docs/selection.md S1–S2：相同摘要的两节中，以额外跨片证据赢得唯一展示位。
- `test_selection_differential_across_rebuilds` → PLAN.md P2、P4 + docs/options.md O3 + docs/selection.md S1–S3：单片节构成多重冲突链，枚举所有合法子集，对照初建、覆盖新增、重开和删组后的分组查询及批量截断。
