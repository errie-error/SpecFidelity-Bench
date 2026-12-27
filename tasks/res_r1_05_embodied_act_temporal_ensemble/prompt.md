# 复现 ACT 动作块的时间集成

滚动预测时机械臂总是追随最新的动作块。按实验记录融合重叠预测，并保证回合隔离。

从 `PLAN.md` 开始，结合 `docs/` 中的正文、附录和实验记录完成修复。仅修改 `src/chunking.py`，保留公开接口。仅用 Python 标准库和 NumPy，在 CPU 上离线运行。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
