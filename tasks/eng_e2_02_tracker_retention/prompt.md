# Checkpoint 清理：合并多轮保留策略决议

训练集群准备开启自动清盘。根据历史提案、评审和发布决议修正 survivors，确保试清理与实际删除一致。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/retention.py`。请直接修改代码，保持其余文件和公开接口不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
