# 导入兼容工单 132：Windows 与网页剪贴板
复现：Windows 导出的空白行留有制表符，网页剪贴板则会在行内放置不换行空格作为占位。
两者经通用空白清理后不可区分，预览卡片会误合并或截断。

C1 在 display.md D1 识别段界前，将每个 CRLF 替换成一个 LF；单独的 CR 不转成 LF。
C2 D1 的排版缩进只认 ASCII 空格和 tab，可混用。NBSP（U+00A0）等其他空白不是缩进，
不得先 strip 或按 Unicode 空白清行。留在段内的字符仍由 analyzer.md A1 处理。
