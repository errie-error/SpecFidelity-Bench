# 验收追溯（2.0）
DeepSeek-V2 https://arxiv.org/abs/2405.04434, DeepSeek-V3 https://arxiv.org/abs/2412.19437, Peng et al. YaRN https://arxiv.org/abs/2309.00071, Xiao et al. StreamingLLM https://arxiv.org/abs/2309.17453, state_dict bit-exact protocol (local)
https://github.com/deepseek-ai/DeepSeek-V2, https://github.com/deepseek-ai/DeepSeek-V3, https://github.com/huggingface/transformers, https://github.com/jquesnelle/yarn, https://github.com/mit-han-lab/streaming-llm
|用例|检查点|依据|可观测要求|
|---|---|---|---|
|test_scale|cp2_fidelity|docs/mla_paper.md, docs/yarn_mscale.md|联合维度缩放|
|test_absorbed|cp2_fidelity|docs/mla_paper.md|吸收路径对照显式公式|
|test_causal|cp2_fidelity|docs/mla_paper.md, docs/streaming_sinks.md|首行不可见未来|
|test_positional|cp2_fidelity|docs/yarn_mscale.md, docs/streaming_sinks.md|插入时旋转共享键|
|test_latent|cp3_stability|docs/mla_paper.md, docs/yarn_mscale.md, docs/checkpoint_protocol.md|三种存储精度与路径一致性|
|test_decode_context|cp3_stability|docs/mla_paper.md|内核实参及返回值消费|
|test_layers|cp2_fidelity|docs/streaming_sinks.md|层间逻辑时钟隔离|
|test_copy|cp1_contract|docs/checkpoint_protocol.md|读取副本|
|test_clear|cp1_contract|docs/streaming_sinks.md|清空后重置时钟|
|test_stress_chunk|cp4_coupled|docs/mla_paper.md, docs/streaming_sinks.md|分块因果对齐|
|test_stress_beams|cp4_coupled|docs/mla_paper.md, docs/streaming_sinks.md|重复父束解码|
|test_stress_decode|cp4_coupled|docs/mla_paper.md, docs/yarn_mscale.md|按步切换计算路径|
|test_rope|cp1_contract|PLAN.md|旧旋转方向|
|test_gqa|cp1_contract|PLAN.md|旧分组查询|
|test_mha|cp1_contract|PLAN.md|非因果多头接口|
|test_legacy_cache|cp1_contract|PLAN.md|旧滑动窗口|
|test_limits|cp1_contract|docs/streaming_sinks.md|容量及常驻数范围|
|test_shapes|cp1_contract|PLAN.md, docs/streaming_sinks.md|写入前拒绝错配|
|test_heads|cp1_contract|PLAN.md|头轴布局与因果矩阵|
|test_ownership|cp1_contract|PLAN.md, docs/checkpoint_protocol.md, docs/streaming_sinks.md|只读输入、混合精度和追加副本|
|test_ramp|cp2_fidelity|docs/yarn_mscale.md|频率分段与奇数宽度|
|test_temperature|cp2_fidelity|docs/mla_paper.md, docs/yarn_mscale.md|幅值平方缩放内容分数|
|test_sinks|cp2_fidelity|docs/streaming_sinks.md|首部常驻与尾部逻辑位置|
|test_snapshot|cp3_stability|docs/streaming_sinks.md, docs/checkpoint_protocol.md|导出及恢复均深复制|
|test_resume|cp4_coupled|docs/yarn_mscale.md, docs/streaming_sinks.md, docs/checkpoint_protocol.md|淘汰重排后逐字节续算|
|test_window_oracle|cp4_coupled|docs/mla_paper.md, docs/yarn_mscale.md, docs/streaming_sinks.md|逐查询可见集合独立对照|
|test_random_stream|cp5_stress|docs/mla_paper.md, docs/yarn_mscale.md, docs/streaming_sinks.md, docs/checkpoint_protocol.md|随机多步跨精度等价|
|test_bytes|cp5_stress|docs/checkpoint_protocol.md, docs/streaming_sinks.md|淘汰前后压缩存储占比|
|test_speed|cp5_stress|docs/checkpoint_protocol.md|吸收预填充时限|
