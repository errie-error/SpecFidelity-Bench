S1. log 保持关闭检查优先（RuntimeError("closed")），再沿用现有 event 校验与名称裁剪，
失败无副作用。窗口号为 step // window，由整个 run 共享。首个有效点开启窗口。
S2. 同窗允许乱序，按 (step, 裁剪后的 name) 唯一，后写替换；pending 按该二元组升序。
跨到更高窗口先封旧窗再开新窗，不补空窗。更低窗口直接返回 False 且零副作用，其余成功返回 True。

S3. 启用回补时，当前窗口号 H 由有效 log 到过的最大窗口确定，与 pending 是否被撤空无关。
覆盖 S2 的低窗拒绝规则：H - lateness <= 窗口号 < H 的 log 在对应已封窗口按 S2 的键替换
或插入，含曾跳过的窗口，成功返回 True，按 archive.md B3–4 再发布。更早的仍返回 False。
跨度按窗口号算，不按已提交批次数算。迟到写入和 correct 都不推进或回退 H，不会封当前窗。
S1 校验仍优先，log 的 value 不接受 null。
