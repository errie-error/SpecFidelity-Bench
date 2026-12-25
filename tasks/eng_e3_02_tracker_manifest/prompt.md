# 复现快照：原子发布与幂等写入

快照目录有文件变更监听器，禁止重复触发或暴露半份 JSON。收紧 snapshot.save 的验证、编码与文件发布契约。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/snapshot.py`。请直接修改代码，保持其余文件和公开接口不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
