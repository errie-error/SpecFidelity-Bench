# 长上下文解码中的低秩状态、位置外推与可恢复计算

## 研究范围

在固定显存预算下，扩大上下文有两种相互独立的途径。一种降低每个位置须保存的表示维度，另一种减少保留的位置数。前者改变投影与乘加顺序，后者改变每次归一化的支持集。位置外推又引入第三个问题：缓存槽位的序号不能继续充当语言模型中的绝对时间。我们以 DeepSeek-V2/V3 的 Multi-head Latent Attention（MLA）为主体，在 NumPy 中比较显式解压和矩阵吸收两种实现，同时引入 YaRN、首部常驻窗口以及可恢复的逐层状态。

仅修改 `src/attention.py` 和 `src/cache.py`，使用标准库与 NumPy。保留原 KVCache 的构造、逐层追加、滑窗、束重排和读取语义。保留原有 rope、attention、split_heads、merge_heads 和 causal_mask 的签名、形状与数值语义，包括 MHA、GQA、非因果模式和右对齐的因果矩阵。新增逻辑不得改变旧函数的默认参数，尤其不把 YaRN 的温度施加到普通注意力路径。

## 接口与输入总体

在 cache 模块公开 MLACache，在 attention 模块公开下列函数，支持按这里给出的次序传参及按名称传参。

```python
MLACache(capacity, sink_size=0)
yarn_rope_mla(x, positions, scale=1.0, original_max_position=4096,
              base=10000.0, beta_fast=32.0, beta_slow=1.0)
yarn_mscale(scale, factor=0.1)
absorbed_context(projected, latent, position_scores, scale)
mla_attention(q_nope, q_pe, c_kv, k_pe, w_uk, w_uv, cache,
              layer=0, absorbed=False, yarn_scale=1.0,
              original_max_position=4096, mscale_factor=0.1)
```

|输入|形状|解释|
|---|---|---|
|q_nope|[B,H,T,D]|每头内容查询|
|q_pe|[B,H,T,R]|各头独立的未旋转位置查询|
|c_kv|[B,T,C]|各头共享的压缩内容|
|k_pe|[B,T,R]|各头共享的未旋转位置键|
|w_uk|[H,C,D]|各头内容键上投影，右乘|
|w_uv|[H,C,V]|各头值上投影，右乘|

所有维度均为正，R 为偶数。数组为有限的 float16、float32 或 float64，数值在正常投影与存储范围内，可只读、可为视图。以上任一秩、公共维度、正长度或奇偶性不符时，在写入前抛 ValueError，禁止依赖隐式广播修复错配。layer 是非负整数层号，absorbed 按真假选择路径（亦接受 0、1）。cache 是调用方持有的 MLACache。一次调用读取该层旧状态、按时间追加 T 个位置，返回独立的 float64 [B,H,T,V] 数组。除指定缓存外不得改变输入，不得改变全局随机状态或产生 RuntimeWarning、ComplexWarning。

## 对照协议

先阅读 mla_paper.md 的推导，确定哪些矩阵可交换计算次序。yarn_mscale.md 规定实际使用的频率与温度，streaming_sinks.md 定义每个查询可见的集合，checkpoint_protocol.md 则限定缓存的所有权和恢复实验。四部分同时适用。例如在窄窗口中切换到吸收路径，不会使插入过的位置键重新获得一次旋转机会。调用者在同一层保持投影权重和位置超参数不变，可以逐块切换 absorbed。

推断使用同一组给定权重，无需实现训练、dropout、归一化层、位置嵌入表学习或输出投影。各头的结果保持独立，值维 V 不必与 D 相等。输入已经完成下投影；历史 token 的恢复实验不提供原始隐藏状态。这样，任何需要重新编码整段前缀的方法都无法从协议规定的状态继续执行。
