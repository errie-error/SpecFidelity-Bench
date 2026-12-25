# P5 交付边界
修改 config、Runner 及 Journal，按 PLAN > incident.md > fairness.md > receipts.md > checkpoint.md > recovery.md > options.md 执行。
开启时每次 step 最多结算一个正向节点（含其全部重试）或一次补偿尝试，两者不能同拍。
有结算返回 True，无事可做返回 False；run 循环至停机，仍只返回正向 states。
补偿超时即使还要重试也算本拍已结算，最早下一拍才能重发；不能插入仅切换阶段的空拍。
恢复点仅限 step 之间，需支持同清单、配置、缓存和插件下的合法快照，另须检查 J2 版本号及 J3 补偿历史。
数据域和开启补偿时的连续运行与重启一致性按 incident.md I1/I2 执行。
保留 report 口径：remaining=总节点数减正向记录数，attempts、errors 只看正向。
options.md O3 启用公平调度时，执行及 J3 回放均按 fairness.md 选下一笔，仍是串行单拍。
