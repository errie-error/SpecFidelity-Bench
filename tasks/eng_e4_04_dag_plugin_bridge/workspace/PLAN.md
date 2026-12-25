# P4 分阶段迁移
保持 Executor(plugins=None)、run(job, inputs)、registry 及内置算子可用。
优先级 PLAN > routing.md > rollout.md > bridge.md > legacy.md。协商后两版均可用才优先调用 execute；
任一处理器抛错均原样传播，禁止探测性调用或异常后切换协议。
Runner 仍负责按次重试，缓存、跳过和已结算节点不得触发解析或调用。

每次进入 run 都是新尝试：按 bridge.md 解析完整路径，再按 rollout.md 协商，
最后按选中协议构造一次隔离调用。失败的插件可能在抛错前更新本实例的 registry；
下一次必须看到新路由、能力及实现，不能沿用先前的选择或被修改过的参数。
不新增 Runner 状态或上下文字段，不复制插件实例。

遇到 bridge.md V3 的分流时，按 routing.md B1/B2 在本次尝试内统一择路和诊断。
路径比较不消耗重试次数；选中后仍只调用一次，即使另有可用路径也不得在本次改投。
