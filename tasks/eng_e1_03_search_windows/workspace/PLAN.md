# 预览升级
P1 只改 parser；保持 words(text) 和 parse(document, settings) 接口及返回类型。
文档按原顺序产出 Passage 列表，沿用 doc_id、空 label，part 在整份文档内从 0 连续编号。
P2 依次应用 docs/display.md 的段界、docs/analyzer.md 的分析规则和展示窗口；尾部以 docs/issue.md 为准。
