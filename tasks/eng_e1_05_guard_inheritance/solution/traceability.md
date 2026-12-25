# 隐藏验收与条款

- `test_ancestors`：docs/groups.md G1、docs/dispatch.md D1、docs/tools.md T1：整段祖先、区分大小写与全局层。
- `test_tail_sizes`：docs/tools.md T1：双星可空，单星不能跨段。
- `test_distance_first`：PLAN.md P1、docs/groups.md G1：层级先于精度，不匹配的近层不阻断。
- `test_literal_count`：docs/tools.md T2：额外字面段优于短单星，精确优于等长双星。
- `test_tie`：docs/issue_17.md I1、PLAN.md P1：迭代器内拒绝优先且稳定。
- `test_fallback`：PLAN.md P1、docs/tools.md T1：精确未命中返回 None，保留预览默认值。

- `test_grandparent_before_global`：PLAN.md P1、docs/groups.md G1、docs/tools.md T1、docs/dispatch.md D1：跳过不适用的父队卡，祖父队的单星卡优先于全局精确卡。
