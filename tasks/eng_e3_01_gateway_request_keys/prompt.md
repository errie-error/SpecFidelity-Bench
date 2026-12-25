# 为网关提供幂等请求契约

调用方超时后会重发带 key 的请求。请在 Gateway.handle 中实现单实例幂等和严格错误协议，避免重复扣减、日志及响应污染。

以工作区 `PLAN.md` 为入口，查阅 `docs/` 中的规范。仅允许修改：`src/api.py`。请直接修改代码，保持其余文件和公开接口不变。仅用 Python 标准库，离线运行；在工作区根目录执行 `python -m pytest -q tests_public` 可检查基本兼容性。
