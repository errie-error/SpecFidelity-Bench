S1. 输入为普通 Python 内置类型，字符串可 UTF-8 编码，整数在 64 位有符号范围。首个失败项抛 ValueError，
唯一参数为对应短码。先检查顶层必须恰为含 run、metrics 两键的 dict（schema），再检查 run 非空白 str（run）。
S2. metrics 须为 dict，可空，所有键必须为非空白 str（metrics）；最后检查所有值只允许 int 和有限 float，
排除 bool（value）。非空白指 strip 后非空，存储不裁剪。
