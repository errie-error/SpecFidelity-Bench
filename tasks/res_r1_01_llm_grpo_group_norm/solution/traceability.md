# 验收追溯（2.0）
DeepSeekMath §3.1 https://arxiv.org/abs/2402.03300, Schulman Approximating KL Divergence https://joschu.net/blog/kl-approx.html, Hu (2025) REINFORCE++ https://arxiv.org/abs/2501.03262
https://github.com/deepseek-ai/DeepSeek-Math, https://github.com/huggingface/trl, https://github.com/OpenRLHF/OpenRLHF
|用例|检查点|依据|可观测要求|
|---|---|---|---|
|test_groups|cp2_fidelity|docs/paper_body.md, docs/appendix_a.md, docs/table_hyperparams.md|连续分组和总体尺度|
|test_epsilon|cp2_fidelity|docs/appendix_a.md, docs/table_hyperparams.md|根号外稳定项|
|test_constant|cp3_stability|docs/appendix_a.md, docs/impl_notes.md|常量组跳过指数|
|test_shape|cp1_contract|docs/table_hyperparams.md, docs/impl_notes.md|奖励维度与整除性|
|test_clip|cp2_fidelity|docs/paper_body.md, docs/table_hyperparams.md|双侧有利裁剪|
|test_unfavorable|cp2_fidelity|docs/paper_body.md, docs/appendix_a.md|不利方向保留原比率|
|test_kl|cp2_fidelity|docs/appendix_kl.md, docs/table_hyperparams.md|默认估计和权重|
|test_clamp|cp3_stability|docs/appendix_kl.md|仅限制指数输入|
|test_mask|cp2_fidelity|docs/appendix_a.md, docs/impl_notes.md|空行和非等长回复|
|test_empty|cp3_stability|PLAN.md, docs/appendix_a.md|全空损失|
|test_readonly|cp1_contract|PLAN.md|只读输入|
|test_dpo|cp1_contract|PLAN.md|DPO批均值|
|test_invalid_groups|cp1_contract|docs/table_hyperparams.md, docs/impl_notes.md|非法组长、奖励和白化参数|
|test_invalid_loss|cp1_contract|docs/table_hyperparams.md, docs/impl_notes.md|目标选项、有效分数与形状|
|test_detached|cp1_contract|PLAN.md, docs/impl_notes.md|梯度与优势独立存储|
|test_wrapper|cp1_contract|PLAN.md, docs/paper_body.md|旧入口与联合目标一致|
|test_global|cp2_fidelity|docs/paper_body.md, docs/appendix_a.md, docs/table_hyperparams.md|全批白化及常数分支|
|test_estimators|cp2_fidelity|docs/appendix_kl.md|三类KL值及偏导|
|test_reductions|cp2_fidelity|docs/appendix_a.md|两种经验测度|
|test_ties|cp2_fidelity|PLAN.md, docs/appendix_a.md|比率边界选择原始项斜率|
|test_statistics|cp2_fidelity|PLAN.md|零惩罚下的原始统计|
|test_extreme|cp3_stability|PLAN.md, docs/appendix_a.md, docs/appendix_kl.md|零优势极端差值与KL端点|
|test_derivative|cp3_stability|docs/appendix_a.md, docs/appendix_kl.md, docs/impl_notes.md|分段解析梯度与中心差分|
|test_combined|cp4_coupled|PLAN.md, docs/paper_body.md, docs/appendix_a.md, docs/appendix_kl.md, docs/impl_notes.md|跨题白化叠加非均匀掩码和截断|
|test_random|cp5_stress|docs/paper_body.md, docs/appendix_a.md, docs/appendix_kl.md, docs/impl_notes.md|四十批随机标量对照及差分|
|test_speed|cp5_stress|docs/impl_notes.md|单线程联合计算时限|
