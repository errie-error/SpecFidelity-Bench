# B1 分支策略
`when` 缺省或 success 要求所有直接父均为成功类；settled 可接受任何终态；
failure 至少有一个业务失败。**三者都必须等所有直接父结束**。条件满足返回 run，不满足 skip，未齐 wait。
没有父时前两者可执行，failure 不可执行。
