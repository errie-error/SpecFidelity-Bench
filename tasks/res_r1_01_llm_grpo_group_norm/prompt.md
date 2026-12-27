# 复现 GRPO 分组目标

同一批次混入多个问题后，奖励尺度和回复长度影响了策略更新。修复优势与损失计算。

从 `PLAN.md` 开始，结合 `docs/` 中的正文、附录和实验记录完成修复。仅修改 `src/alignment.py`，保留公开接口。仅用 Python 标准库和 NumPy，在 CPU 上离线运行。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
