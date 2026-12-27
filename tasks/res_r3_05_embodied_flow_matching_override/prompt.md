# 修正反向时间动作流与夹爪积分

新增 training_pair(action, noise, t)、time_grid(steps, shift=2.)、sample_actions(field, noise, steps, shift=2., gripper=None)。

从 `PLAN.md` 开始，结合 `docs/` 中的实验资料完成复现。仅修改 `src/flow.py`。仅用 Python 标准库和 NumPy，在 CPU 上离线运行，随机种子为 42。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
