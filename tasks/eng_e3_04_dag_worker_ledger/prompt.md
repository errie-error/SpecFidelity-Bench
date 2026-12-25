# DAG 事件账本：严格转移与幂等回放

收紧异步 worker 的事件接收接口，保证乱序、重复投递和非法请求下的状态与增量记录一致。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/ledger.py`。请直接修改代码，保持其余文件和公开接口不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
