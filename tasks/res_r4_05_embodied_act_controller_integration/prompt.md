# 集成 ACT 动作块与关节安全控制

在 chunking.py 修复 ActionChunkEnsembler(K, action_dim, q=1, m=0.01)，在 controller.py 新增 SafeController(policy, ensemble, low, high, v_max, a_max, dt)，复用 rollout。

从 `PLAN.md` 开始，结合 `docs/` 中的实验资料完成复现。仅修改 `src/chunking.py`、`src/controller.py`。仅用 Python 标准库和 NumPy，在 CPU 上离线运行，随机种子为 42。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
