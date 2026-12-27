# 按勘误修复末端信噪比与动作反推

实现 enforce_zero_terminal_snr(betas) 和 ActionDDIM(betas, steps, low, high)，公开重标定后的 alpha_bar 和 timesteps。

从 `PLAN.md` 开始，结合 `docs/` 中的实验资料完成复现。仅修改 `src/diffusion.py`。仅用 Python 标准库和 NumPy，在 CPU 上离线运行，随机种子为 42。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
