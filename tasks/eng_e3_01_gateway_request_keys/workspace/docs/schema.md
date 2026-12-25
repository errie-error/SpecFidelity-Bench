# HTTP 适配
S1 输入是 dict，按顺序取首错：tenant/model/prompt 任一不是非空字符串 → 400 bad_request；
显式 key（包括值为 None 的情况）不是 1–32 个 ASCII 字母、数字、下划线或连字符 → 400 bad_key；
模型无法解析 → 404 unknown_model；units 不是正整数（排除 bool，省略取 1）→ 400 bad_units。
不修剪字符串，忽略其余字段。
S2 上述错误和冲突严格返回 {"status": 整数, "error": 代码字符串}；限流与上游响应仍走旧格式。
