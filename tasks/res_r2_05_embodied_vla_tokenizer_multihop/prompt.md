# 复现机器人动作的词表尾部编码

用 VLAActionTokenizer(q1, q99, vocab_size, gripper=None, threshold=0.5) 对齐机器人统计量和语言词表。gripper 为可选非负通道索引。

从 `PLAN.md` 开始，结合 `docs/` 中的实验资料完成复现。仅修改 `src/tokenizer.py`。仅用 Python 标准库和 NumPy，在 CPU 上离线运行，随机种子为 42。在工作区根目录执行 `python -m pytest -q tests_public` 检查兼容性。
