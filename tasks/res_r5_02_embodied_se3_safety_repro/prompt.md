# 复现 SE(3) 安全航点跟踪实验

在 se3.py 实现 slerp(q0,q1,alpha)、so3_exp(w)、so3_log(R)、se3_error(current_pose,target_pose)。沿用 wxyz 四元数、列向量和 4×4 齐次位姿，输入保持不变。

从 `PLAN.md` 开始，结合 `docs/` 中的实验资料完成复现。仅修改 `src/se3.py`、`src/controller.py`。仅用 Python 标准库和 NumPy，在 CPU 上离线运行，随机种子为 42。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
