# v3/A 回收决议
汇合改回任一路径即可，屏障规则保留。已结算节点（ok/cached/failed/skipped/cancelled）
不改且截断该路径，即使它是起点。running 改为 draining 且暂缓下传；已有 draining 同样截断。
