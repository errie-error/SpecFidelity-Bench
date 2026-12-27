# 复现 DreamerV3 想象训练与逐位续训

从 `PLAN.md` 开始，结合 `docs/` 中的论文摘记与实验记录完成实现。仅修改 `src/world_model.py`、`src/advantages.py`、`src/trainer.py`，保留公开接口。仅用 Python 标准库和 NumPy，在 CPU 上离线运行，随机种子默认 42。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
