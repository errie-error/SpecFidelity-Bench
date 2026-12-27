# 验收依据

Ho et al., DDPM (NeurIPS 2020) https://arxiv.org/abs/2006.11239；Nichol & Dhariwal, Improved DDPM (ICML 2021) https://arxiv.org/abs/2102.09672；Song et al., DDIM (ICLR 2021) https://arxiv.org/abs/2010.02502；Ho & Salimans, Classifier-Free Diffusion Guidance (2022) https://arxiv.org/abs/2207.12598；Saharia et al., Imagen (NeurIPS 2022) https://arxiv.org/abs/2205.11487；Chi et al., Diffusion Policy (RSS 2023) https://arxiv.org/abs/2303.04137

DDPM https://github.com/hojonathanho/diffusion；Improved DDPM https://github.com/openai/improved-diffusion；DDIM https://github.com/ermongroup/ddim；CFG (community implementation) https://github.com/lucidrains/classifier-free-guidance-pytorch；Imagen (community implementation) https://github.com/lucidrains/imagen-pytorch；Diffusion Policy https://github.com/real-stanford/diffusion_policy

公开 test_smoke 检查共享骨架。隐藏测试按下表核对各篇摘编与本地协议。

|测试|检查点|依据|验收内容|
|---|---|---|---|
|test_cosine|CP2|docs/refs/ddpm_ho2020.md、docs/refs/iddpm_nichol2021.md|余弦方差上限与累计保真度|
|test_stride|CP2|PLAN.md|leading 向下整除|
|test_invalid|CP1|PLAN.md|推断长度范围|
|test_terminal|CP2|docs/refs/ddpm_ho2020.md、docs/refs/ddim_song2021.md|干净端点与噪声反演|
|test_jump|CP2|docs/refs/ddpm_ho2020.md、docs/refs/ddim_song2021.md|跨步保留相同噪声|
|test_variance|CP2|docs/refs/ddim_song2021.md|随机项与方向方差预算|
|test_clip|CP2|docs/refs/ddim_song2021.md、docs/refs/imagen_thresholding2022.md|静态裁剪后重新分解|
|test_window|CP1|docs/refs/diffusion_policy_chi2023.md|时间对齐与独立副本|
|test_bounds|CP1|docs/refs/diffusion_policy_chi2023.md|完整窗口边界|
|test_legacy_diffusion|CP1|PLAN.md|旧日程与加噪反演|
|test_options|CP1|PLAN.md、docs/refs/iddpm_nichol2021.md|参数区间与单步训练表|
|test_exact_shapes|CP1|PLAN.md、docs/refs/cfg_ho2022.md|拒绝广播及缺失随机扰动|
|test_transition_bounds|CP3|PLAN.md、docs/refs/ddim_song2021.md|时间与随机强度边界|
|test_guidance|CP2|docs/refs/cfg_ho2022.md|条件系数端点及外推|
|test_nonfinite|CP3|PLAN.md、docs/refs/cfg_ho2022.md、docs/refs/imagen_thresholding2022.md|非有限输入拒绝|
|test_percentile|CP2|docs/refs/imagen_thresholding2022.md|分样本线性分位数与动态优先|
|test_threshold_modes|CP1|PLAN.md、docs/refs/imagen_thresholding2022.md|静态范围及关闭时复制|
|test_precision|CP3|docs/refs/iddpm_nichol2021.md、docs/refs/ddim_song2021.md、docs/refs/imagen_thresholding2022.md|末端精度与输入保护|
|test_guided_trajectory|CP4|PLAN.md、docs/refs/ddpm_ho2020.md、docs/refs/ddim_song2021.md、docs/refs/cfg_ho2022.md、docs/refs/imagen_thresholding2022.md|双分支引导、阈值与随机方向联合积分|
|test_snapshot|CP1|PLAN.md|零步快照结构与隔离|
|test_invalid_resume|CP3|PLAN.md|非法恢复记录与参数|
|test_resume|CP4|PLAN.md、docs/refs/ddim_song2021.md、docs/refs/cfg_ho2022.md、docs/refs/imagen_thresholding2022.md、docs/refs/diffusion_policy_chi2023.md|分段续采逐位相同并滚动执行|
|test_single_prediction|CP4|PLAN.md、docs/refs/cfg_ho2022.md|单支输出兼容与完成态恢复|
|test_batch_independence|CP5|docs/refs/imagen_thresholding2022.md、docs/refs/diffusion_policy_chi2023.md|多轴独立归约与高维窗口|
|test_random_splits|CP5|PLAN.md、docs/refs/iddpm_nichol2021.md、docs/refs/ddim_song2021.md|随机分段与极端网格|
