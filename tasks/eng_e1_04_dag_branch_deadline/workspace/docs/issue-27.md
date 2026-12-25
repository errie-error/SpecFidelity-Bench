# D1 排队也计费
timeout 缺省或为 None 才关闭。显式 0 表示不分配执行窗口。
窗口耗尽（按 rollout.md Q1 判定）返回动作字符串 timeout，不是父状态 timed_out。
