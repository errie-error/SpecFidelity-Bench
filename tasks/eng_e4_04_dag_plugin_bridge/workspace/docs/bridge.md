# V1 路由
注册值为字符串即别名，执行时从当前实例 registry 沿名称逐跳解析，允许指向覆盖后的内置名。
仅检查实际调用链，遇环 ValueError("alias cycle")，缺失 LookupError(第一个缺失名称)。
灰度别名也可写为字典 `{"target": "目标名", "versions": [1]}`，与字符串别名可混用。
这种字典只表示一跳转发，不是处理器。其限制见 rollout.md；即使前面的限制已排除
所有版本，也要先报告链上的缺名或环。终点名称指最后一个非别名注册项的键。
# V2 对象版
终点处理器支持旧调用或 execute(ctx)。ctx 是唯一位置参数，字典恰含 node=job["id"]、
op=入口名、resolved=最终名称、value 和 inputs（按 L2 深拷贝）。每次新建，结果直接返回。
若 execute 不可调用则只能协商旧协议。所有对象版作业均提供 id。

# V3 机房分流
V1 字典的 `target` 也可为非空有序列表，例如
`{"target": [{"name": "east", "cost": 2}, {"name": "west", "cost": 0}], "versions": [1, 2]}`。
各项给出下一跳注册名与非负整数转发成本；原有单目标跳转成本为零。分流可嵌套或汇合，
该字典的 versions 对各出口均生效。假定格式合法、展开规模小；选择与报错见 routing.md。
