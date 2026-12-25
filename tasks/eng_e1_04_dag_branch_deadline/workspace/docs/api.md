# A1 输入域
parents 是父 ID 到状态的字典。pending、running、retry 未结束；ok、cached 成功；
仅 failed 属业务失败；skipped、cancelled、timed_out 也是终态。输入枚举均合法。
job 为配置字典。age 是队列服务提供的非负整数毫秒（计时起点见 rollout.md Q1）；timeout 为同单位非负整数或 None。
