# 实验指标流：跨窗纠位、再发布与复现

训练节点可能迟报，还可能把一批原始测量值记到错误的指标或步号上。请在现有配置、记录器、归档和报表中接入按步分窗，支持有限期补录、Recorder.correct 批量更正和 Archive.publications 再发布记录。更正单应能安全迁移或互换已有点，并让仪表盘、实时查询与最终复现快照一致。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/archive.py`、`src/config.py`、`src/recorder.py`、`src/report.py`。请直接修改代码，保留已有公开接口，其余文件不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
