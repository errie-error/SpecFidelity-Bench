# O 配置边界
settings 返回原 retries、cache 字段并增加 rollback（默认 False）；显式值只收 bool，
否则 ValueError("rollback")。关闭时保留 v1 继续执行独立分支、失败依赖跳过的行为。
正向仍先查缓存，重试次数由节点覆盖全局。

# O2 补偿声明
节点可选 `undo` 为已注册的算子名（旧式），或 `{"op": "算子名", "retries": 2}`
（回执式，两个字段必有）。回执式的 retries 是该节点补偿的额外重发上限，
不读正向节点或全局重试配置，零也使用回执协议。算子名均合法且已注册。
仅当 rollback 开启时，Runner 构造期间校验全图回执式预算（包括未来可能命中缓存
或不执行的节点）：必须为非负 int，拒绝 bool，否则抛 `ValueError("undo.retries")`。
关闭时忽略 undo，settings 返回值不再增加新字段。

# O3 调度选择
Runner 的 options 可额外指定 `undo_order: "fair"`（只考虑缺省或该字符串）。
仅 rollback 开启且指定此项时应用 fairness.md；缺省仍按 R1 逆序、A2 连续重发。
这是 Runner 的调度提示，不改变 settings 的三个返回字段，也不写入快照。
