## W1 判定校验
allowed 必须为 bool；reason 只能是字符串 listed（允许或拒绝）、sample（仅允许）、
limit 或 unlisted（仅拒绝）；不符合组合抛 ValueError("decision")。
随后检查 key：listed 要求非空白字符串，limit 可为 None 或非空白字符串，其他必须 None；
失败抛 ValueError("source")。合法值原样保留。
## W2 字段与输出
保留 event 七字段、原有 reason 和 Journal 查询接口。lines 逐条按追加顺序输出紧凑
JSON，键递归排序，中文不转义，以换行分隔且无尾换行。输入 notes 为 JSON 对象（键为字符串）。
