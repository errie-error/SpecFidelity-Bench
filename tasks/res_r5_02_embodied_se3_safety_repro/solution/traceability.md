# 隐藏验收与条款对应

Lynch & Park, Modern Robotics (2017), Ch. 3, https://modernrobotics.northwestern.edu/；SciPy Rotation/Slerp, https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.transform.Slerp.html

https://github.com/NxRLab/ModernRobotics, https://github.com/scipy/scipy

对照 modern_robotics/core.py 的 MatrixExp3、MatrixLog3、MatrixLog6 和 SciPy Slerp 的最短弧。扭量分量顺序按任务调整。控制器采用解耦位置和旋转更新，工作空间为本地实验。

- `test_hemisphere` → docs/paper_body.md B1、PLAN.md P1
- `test_small` → docs/paper_body.md B1
- `test_tiny` → docs/paper_body.md B2
- `test_pi` → docs/paper_body.md B2
- `test_body` → docs/paper_body.md B3、PLAN.md P1
- `test_twist` → docs/paper_body.md B2、docs/paper_body.md B3
- `test_projection` → docs/benchmark.md S1、PLAN.md P2
- `test_limits` → docs/benchmark.md S2
- `test_short` → docs/benchmark.md S2、PLAN.md P1
- `test_budget` → PLAN.md P3
- `test_repeated` → PLAN.md P3、docs/benchmark.md S2
- `test_stress_route` → docs/benchmark.md S1、docs/benchmark.md S2、docs/benchmark.md S3、PLAN.md P3、docs/paper_body.md B2
- `test_stress_rotations` → docs/paper_body.md B2、docs/benchmark.md S2、PLAN.md P3
- `test_legacy_se3` → PLAN.md P9
- `test_legacy_controller` → PLAN.md P9
- `test_smoke`（公开） → PLAN.md P9
