# 可恢复的动作扩散采样

按 `PLAN.md` 选取本地文献，复现 DDIMActionScheduler。将无分类器引导、动态阈值、随机跳步和断点续采接入同一动作生成流程，再提取滚动执行段。保留旧接口。仅修改 `src/diffusion.py`，使用标准库和 NumPy 在 CPU 上离线运行。默认种子为 42。可在工作区根目录运行 `python -m pytest -q tests_public` 检查兼容性。
