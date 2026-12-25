# 流式适配器
S1 events 可为一次性迭代器。每项都有 kind。只有 delta 的 tokens 是生成增量；
usage 为调试快照，其他未知事件忽略。所有 tokens 和 inputs 是非负整数。
S2 delta 可带非负整数 seq；没有 seq 的老帧逐条计入。
S3 缓存快照是独立事件 `{"kind":"cache","tokens":n}`，n 是本次请求截至该帧的缓存输入量。
调试通道也会上报 `{"kind":"usage","cache":{"tokens":n}}`。两种上报的账务边界见 incident_91.md。
