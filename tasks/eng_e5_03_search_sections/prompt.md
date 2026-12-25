# 技术手册检索：跨片章节召回与多样化精选

为本地手册接入可持久化的章节检索。普通章节模式按片返回；精选模式还要找回证据分散在同一节不同片段的章节，并在多本手册复用相同范例时选出有代表性、不重复的结果。请联动 `Search.build` 的配置、解析、倒排、评分和 `Index.candidates`，保证导入、删组和重开后 `Search.search` / `batch` 一致。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/config.py`、`src/index.py`、`src/parser.py`、`src/scoring.py`。请直接修改代码，保持其余文件和公开接口不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
