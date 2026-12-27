# 集成动态 YaRN 与流式注意力缓存

从 PLAN.md 开始，结合 docs/ 中的论文与实验记录完成实现。仅修改 src/attention.py、src/cache.py，保留旧接口。仅用 Python 标准库和 NumPy，在 CPU 上离线运行。在工作区根目录执行 python -m pytest -q tests_public 检查兼容性。
