# 落地推理服务降级策略定版

将 router.dispatch 的旧降级逻辑升级到本期上线口径。历史提案仍在仓库中，请消解冲突并保证网关可回放调用顺序。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/router.py`。请直接修改代码，保持其余文件和公开接口不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
