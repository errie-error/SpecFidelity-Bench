# P3 单实例线性提交
仅改 Ledger，保留构造、states、apply(key,node,event)、counts() 与 since(seq)。
按 PLAN > wire.md > machine.md 执行。apply 判定顺序：键格式、历史键分流、节点存在、
事件已知、当前态允许。错误统一 ValueError(对应大写码)，依次 KEY、CONFLICT、NODE、EVENT、
TRANSITION。失败无副作用（含不占键或序号）；同一实例键全局唯一。节点与事件参数为字符串。
