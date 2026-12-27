# 修复并行轨迹的 GAE

超时重置后，新回合的奖励泄漏到上一回合。修复优势估计与批标准化。

从 `PLAN.md` 开始，结合 `docs/` 中的正文、附录和实验记录完成修复。仅修改 `src/advantages.py`，保留公开接口。仅用 Python 标准库和 NumPy，在 CPU 上离线运行。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
