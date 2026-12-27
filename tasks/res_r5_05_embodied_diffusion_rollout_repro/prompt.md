# 复现双峰避障策略的滚动扩散实验

diffusion.py 提供 predict_noise(x,means,weights,alpha_bar,variance) 与 sample_chunk(means,weights,initial,steps=12,variance=1e-6)。chunking.py 提供 ObservationBuffer(To) 和 execution_slice(chunk,To,Ta)。

从 `PLAN.md` 开始，结合 `docs/` 中的实验资料完成复现。仅修改 `src/diffusion.py`、`src/chunking.py`、`src/controller.py`。仅用 Python 标准库和 NumPy，在 CPU 上离线运行，随机种子为 42。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
