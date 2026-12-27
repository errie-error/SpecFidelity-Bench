# SpecFidelity-Bench · 双赛道 50 题

评测代码 Agent 能否整合分散的规范、处理冲突并在已有 Python 项目中实现需求。两个赛道各有 25 题，每层各 5 题。

| 赛道 | 领域 | 公开用例 | 隐藏用例 | 拦截的错误变体 |
|---|---|---:|---:|---:|
| [Track 1 · Engineering](docs/engineering_tasks.md) | 模型网关、实验追踪、混合检索、DAG 调度、策略管理 | 65 | 352 | 117 |
| [Track 2 · Research](docs/research_tasks.md) | 大语言模型、强化学习、具身智能（含 5 道 v2.0 强化试点题） | 25 | 387 | 146 |

[评分规范](docs/benchmark_spec.md) · [50 题自检报告](reports/all_validation.json) · [修订记录](docs/revision_log.md) · [分工](docs/contributions.md)

### 归档实跑结果（`deepseek-flash` · `reasoning_effort=max` · `mini-SWE-agent==3.1.0`）

| 归档目录 | 范围 | 最终工作区通过 | 严格提交通过 (`Submitted`) | 隐藏用例通过 | 说明 |
|---|---|---:|---:|---:|---|
| [results/flash_max](results/flash_max/summary.json) | Track 1 工程 L4 5 题 + L5 3 题 | 8/8 (100.0%) | 0/8 (0.0%) | 195/195 (100.0%) | 8 题均用满 20 步 (`LimitsExceeded`)；离线回放 8/8 一致 |
| [results/flash_max_research](results/flash_max_research/summary.json) | Track 2 研究全量 25 题（v1.0 基线） | 22/25 (88.0%) | 12/25 (48.0%) | 327/331 (98.8%) | v2.0 升级前全量基线与轮次曲线 (`checkpoint_curve.json`) |
| [results/flash_max_v2_pilot](results/flash_max_v2_pilot/summary.json) | Track 2 5 道 v2.0 强化试点题（每层 1 题） | 2/5 (40.0%) | 0/5 (0.0%) | 99/126 (78.6%) | CP1–CP5 严格评分、零警告/零全局 RNG 约束；离线回放 5/5 一致 |

## 安装与自检

从仓库根目录运行。建议 Linux 和 Python 3.12。生产评分和回放需要 Git、Bubblewrap、`prlimit` 及允许创建非特权用户命名空间的宿主机。自检仅运行可信题库副本。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m harness.validate_tasks --track all --report .local/check.json
.venv/bin/python -m harness.catalog
```

`catalog` 读取已归档的 `reports/all_validation.json`。维护者更新题库时，先将上面的 `--report` 改为该路径并确认 50/50 通过，再生成两套清单。宿主机可运行 `SPECFIDELITY_HOST_TESTS=1 .venv/bin/python -m pytest -q` 加测隔离环境。

## 离线基线、回放与图表

每次运行使用新的输出目录。默认选择全部 50 题，支持 `--track engineering`、`--track research` 和重复的 `--task`。参考解预期通过 50 题，起始代码预期通过 0 题。回放无需 API。

```bash
.venv/bin/python -m harness.run_baseline --adapter golden --track all --output .local/golden
.venv/bin/python -m harness.run_baseline --adapter starter --output .local/starter
.venv/bin/python -m harness.replay_mini .local/golden
.venv/bin/python -m harness.replay_mini results/flash_max
.venv/bin/python -m harness.replay_mini results/flash_max_v2_pilot
.venv/bin/python -m harness.checkpoint_eval results/flash_max_v2_pilot --turns 6 10 15 20 --plots --jobs 5
.venv/bin/python -m harness.analyze_results .local/golden --plots
.venv/bin/python -m harness.analyze_results --compare .local/golden .local/starter --out .local/paper
cp -r results/flash_max .local/flash_copy
.venv/bin/python -m harness.analyze_results .local/flash_copy --plots
```

单次分析会写入运行目录，请始终在副本中分析历史归档。图表位于 `figures/`，比较表包括 CSV、Markdown 和可由 LaTeX 的 `booktabs` 包渲染的 `comparison_table.tex`。多次试验加 `--trials 3`，根目录保存聚合指标，分析和回放分别指定 `trial_01/` 等子目录。

## OpenAI 兼容接口与 mini-SWE-agent

在仓库外的 `../.env` 中提供 `OPENAI_API_BASE`（HTTPS 地址，按服务商要求包含版本路径）和 `OPENAI_API_KEY`，或设置同名环境变量。显式 `--api-base` 优先，`--api-key-env` 可指定密钥变量名。选择支持 Chat Completions 和 Bash 工具调用的模型。调用会产生费用。

```bash
.venv/bin/python -m venv .local/mini_runtime
.local/mini_runtime/bin/python -m pip install -r requirements-mini.txt
.local/mini_runtime/bin/python -m pip install --no-deps mini-swe-agent==3.1.0
.local/mini_runtime/bin/python -m harness.run_baseline --adapter openai_mini \
  --model deepseek-flash --env ../.env --reasoning-effort max --jobs 4 --output .local/model
.venv/bin/python -m harness.analyze_results .local/model --plots
```

默认每题 20 步、600 秒，每次请求最多 32768 个输出 token，工具限时 30 秒。推理强度可省略。默认只回传最近一个助手轮次的推理内容，需保留全部历史时使用 `--no-prune-reasoning-history`。历史工程专用入口 `harness.run_mini` 仍使用原 DeepSeek 配置。

## 外部 CLI

以下离线示例读取题面并打印工作区路径，不修改代码。模板按 argv 解析，替换 `{prompt_file}` 和 `{workspace}`，不会隐式启动 shell。

```bash
.venv/bin/python -m harness.run_baseline --adapter cli --wall-time 60 \
  --cli-cmd '/usr/bin/python3 -c "import sys; print(open(sys.argv[1]).read(), sys.argv[2])" {prompt_file} {workspace}' \
  --output .local/cli
```

替换为已安装的原生 Agent 命令时，使用非交互模式，必要时通过 `--cli-key-env OPENAI_API_KEY` 显式提供一个宿主环境中的 `*_API_KEY` 或 `*_TOKEN`。请勿在命令行中写入密钥。CLI 可联网，使用临时 HOME，仅读取系统工具、必要的网络配置和题面，并能读写工作区。位于 /usr 之外的独立可执行文件单独挂载，依赖宿主登录目录或其他安装目录的工具需要先适配。只运行可信 CLI。退出码 0 视为提交，工具内部调用及 token 用量不可见，记录为 0。
