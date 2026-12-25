# 验收溯源

- `test_bytes`：docs/wire.md W1 + docs/schema.md S2 + PLAN.md P1–2 原始空格、字节与返回
- `test_priority`：docs/schema.md S1–2 + PLAN.md P1 首错与禁写
- `test_numbers`：docs/schema.md S2 + PLAN.md P1 排除非数值
- `test_repeat`：docs/wire.md W1–2 等字节不触碰
- `test_failure`：PLAN.md P2–3 + docs/wire.md W2 运行时与模块别名注入、故障隔离
- `test_repair`：docs/wire.md W1–2 + docs/schema.md S2 空表修复
- `test_legacy`：docs/wire.md W2 + PLAN.md P2 旧格式兼容

- `test_validate_before_io`：PLAN.md P1、P4 + docs/schema.md S1–2 首错前不得探测路径、读写或创建临时文件
- `test_first_failure`：PLAN.md P2–4 + docs/wire.md W1–2 首次发布替换失败时保留缺失状态、原异常与规范临时字节
