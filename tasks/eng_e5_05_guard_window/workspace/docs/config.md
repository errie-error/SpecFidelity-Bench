## C1 计费配置
configure 先按旧逻辑读取 limit 与 limits（团队覆盖优先），再读 window，最后 rates。
Settings 新增 span、rates，旧模式二者均为 None，忽略 rates 输入。新模式 span 为 window
值，必须是正整数；rates 为工具名到非负整数的独立字典，缺省空字典，输入键保证为字符串。
整数均排除 bool。违规抛 ValueError("window") 或 ValueError("rates")，取首个错误。

## C2 冲正工具
Settings 增加 `reversal_tool`，默认 None。无 window 时忽略同名配置；分期时缺省关闭，
显式提供则在 rates 校验完后要求为 strip 后非空的字符串，否则抛 ValueError("reversal_tool")。
存储 strip 后的名称，对 Job 字段不作清洗。其费率即使配置也不用于计算退款。

## C3 合并退单开关
Settings 增加 `pool_reversals`，默认 False。只有 C2 已启用时才读取该同名配置，
显式值必须为 bool，否则抛 `ValueError("pool_reversals")`；其余模式忽略此项。
