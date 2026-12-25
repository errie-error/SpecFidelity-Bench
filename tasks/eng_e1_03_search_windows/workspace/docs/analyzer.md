# 分析器
A1 查询及每段正文均先对整个字符串 casefold，再用 Python Unicode 正则 `\w+` 提取，返回保序 tuple，不去重。
A2 丢弃且仅丢弃完整 token 属于 a、an、the、of、and 的词。先丢弃再计宽；无词不出块。
