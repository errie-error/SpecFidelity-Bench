W1. 使用标准 json.dumps，所有层键排序，无额外空格，非 ASCII 不转义，结尾恰一个 LF，UTF-8 无 BOM。
W2. 仅现有字节完全相同时返回 False 且不写入、不替换；旧格式或损坏内容直接覆盖。load 继续读取历史 JSON。
