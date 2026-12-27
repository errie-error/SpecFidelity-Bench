# 复现动作序列的 DDIM 调度与滚动切片

将余弦训练日程、稀疏反推和滚动执行接到 DDIMActionScheduler(steps, inference_steps, clip_sample=False)。公开 betas、alpha_bar、timesteps 数组。

从 `PLAN.md` 开始，结合 `docs/` 中的实验资料完成复现。仅修改 `src/diffusion.py`。仅用 Python 标准库和 NumPy，在 CPU 上离线运行，随机种子为 42。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
