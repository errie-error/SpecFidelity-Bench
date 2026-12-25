# L1 旧清单
plugins 为名称到处理器的字典；每个实例构造时浅拷贝注册表，用户项可覆盖内置，保留处理器身份。
op 缺省 const；const 返回 value（缺省 None），sum 对父值求和再计入起始值（None 按 0），
fail 抛 RuntimeError(str(value))。
原生 collect（含别名解析到它）在 Runner 和直接调用 Executor.run 时规则相同：
若 job 提供 needs，只收集其中各 ID 的父值，按 ID 首次出现顺序去重，所需 ID 均在 inputs 中；
缺省 needs 则按 inputs 插入顺序收集全部值。用户插件即使覆盖 collect 也按原顺序接收完整 inputs。
# L2 旧调用
函数接收两个位置参数 value、inputs（父 ID 到返回值），各自深拷贝。返回值不包装。
Runner 捕获异常，额外执行至多 retries 次；每次得到干净输入，失败耗尽记录异常字符串。
失败的依赖使子节点 skipped；缓存命中记 cached；恢复时跳过日志前缀。

L2 同样约束 L1 的原生 collect，直接调用和通过 bridge.md V1 别名调用均不例外。
返回列表内的可变子对象不得与调用方的 inputs 共享引用；不能只复制外层字典。

# L3 存量 SDK 回调
协议 1 还支持 `def run(value, /, *, inputs)` 这类回调，含绑定方法、偏应用和可调用实例。
按 Python 调用签名判断：若能绑定两个位置参数，必须走 L2（即使也支持关键字）；
否则首参仍按位置传，第二个仅以 `inputs=` 传。可用标准库 inspect.signature 和
Signature.bind 在调用前判断；无法取得签名的旧插件按 L2。约定旧接口至少支持上述
一种形式。签名选择不改变复制规则；插件体内的 TypeError 不是改换调用方式的依据。
