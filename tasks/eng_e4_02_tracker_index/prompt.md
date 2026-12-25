# Checkpoint 日志：双层索引迁移与三方回并

长跑实验迁移期间，主库可能清理 checkpoint，离线节点也会独立修订同一文件的嵌套标注。将线性查询重构为按 run 和 step 索引，为 Index 增加 changes 和 merge。除原有整行回并外，让同步端可选择按字段协调并发修改，保留可追溯、可重试的历史，确保旧版工具仍能读取回退导出。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/index.py`。请直接修改代码，保留已有公开接口，其余文件不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
