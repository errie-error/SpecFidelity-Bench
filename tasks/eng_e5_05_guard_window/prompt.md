# 画室分期额度与审计回放

为离线批量绘制引入分期团队额度。已扣费的绘制单可以分次冲正，月底补交的冲正还会影响下一期可用额度。合并退单时，财务只给候选原单、总单位数和退款上限，需要共同决定每单退多少。接通 `configure`、`Budget`、`Studio.submit` 和 `Journal`，让独立记账、回执审计和现有 `replay` 在重投、跨期及策略变化时一致。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/budget.py`、`src/engine.py`、`src/journal.py`、`src/settings.py`。请直接修改代码，按规范扩展接口，保持其余文件和旧调用兼容。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
