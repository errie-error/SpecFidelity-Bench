# 实验目录：跨来源筛选复现批次

同一个数据集标签可能由项目、训练容器或提交人提供。升级 search 和 Catalog.select，让复现实验的筛选结果一致。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/catalog.py`。请直接修改代码，保持其余文件和公开接口不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
