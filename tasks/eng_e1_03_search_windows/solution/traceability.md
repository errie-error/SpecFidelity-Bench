# 验收条款映射

- `test_whole_tokens` → docs/analyzer.md A1–A2：完整词、Unicode、重复

- `test_paragraphs` → docs/display.md D1 + docs/import.md C1–C2 + PLAN.md P1：跨行、空段与编号

- `test_short_tail` → docs/analyzer.md A2 + docs/display.md D2 + docs/issue.md I1：过滤后计宽及短尾

- `test_exact_end` → docs/issue.md I1：整窗后停止

- `test_empty_and_unit` → PLAN.md P1 + docs/issue.md I2 + docs/analyzer.md A2：无空块

- `test_query_alignment` → PLAN.md P2 + docs/analyzer.md A1–A2：共享查询分析和旧标点行为

- `test_windows_indented_break` → docs/import.md C1–C2 + docs/display.md D1 + PLAN.md P1：CRLF 与混合缩进切段，两侧均有保留词。
- `test_nbsp_is_not_indentation` → docs/import.md C2 + docs/display.md D1 + docs/analyzer.md A1：含 NBSP 的行不切段，分词后仍在同一窗。
