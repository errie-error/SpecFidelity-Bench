# v1/R 控制面
graph 为 Graph，states 是恰好包含全部节点的可变字典。由 target 起沿下游边传播，
任一上游传来即命中；按 graph.order 顺序返回本次实际变更的 ID 列表，每节点至多一次。
pending/running/retry 原地改 cancelled。ok/cached/failed/skipped/cancelled 原值不动但继续传递。
未知起点忽略。不得修改图。
