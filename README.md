# SpecFidelity-Bench · 工程赛道

评测代码 Agent 如何整合多份规范、处理冲突，并在现有 Python 项目中实现需求。25 道题覆盖模型网关、实验追踪、混合检索、DAG 调度和策略管理，每个领域各 5 题。

[题目索引](docs/engineering_tasks.md) · [题目格式与评分](docs/benchmark_spec.md) · [示例：网关降级策略](tasks/eng_e2_01_gateway_fallback_override/prompt.md)

## 结果

| 项目 | 范围 | 结果 |
|---|---|---|
| [题库自检](reports/engineering_validation.json) | 25 题 | 参考解两轮通过 65 个公开和 352 个隐藏用例，拦截 117 个错误实现 |
| [Flash Max 实跑](results/flash_max/summary.csv) | L4 的 5 题、L5 的 3 题 | 通过 8/8 题、195/195 个隐藏用例 |

实跑使用 mini-SWE-agent 3.1.0 和 `deepseek-flash`，思考强度 `max`，每次最多输出 32,768 tokens，每题限 20 次调用、600 秒。8 题均用满调用次数，按停止时的工作区判分。[运行配置](results/flash_max/run_config.json) · [分项统计](results/flash_max/summary.json) · [补丁与轨迹](results/flash_max/per_task/)

## 本地验证

Linux、Python 3.11+。离线回放需要 Git、Bubblewrap、`prlimit` 和非特权用户命名空间。以下命令从仓库根目录执行。

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python harness/validate_tasks.py --track engineering --report .local/check.json
.venv/bin/python -m harness.replay_mini results/flash_max
```

单题自检：`.venv/bin/python harness/validate_tasks.py --task eng_e2_01_gateway_fallback_override`。

## 运行模型

在仓库外的 `../.env` 设置 `OPENAI_API_BASE=https://api.deepseek.com`、`MODEL_NAME=deepseek-flash` 和 `OPENAI_API_KEY`。运行器默认评测 25 题，可用 `--task` 指定题号。调用 API 会产生费用。

```bash
python -m venv .local/mini_runtime
.local/mini_runtime/bin/python -m pip install -r requirements-mini.txt
.local/mini_runtime/bin/python -m pip install --no-deps mini-swe-agent==3.1.0
.local/mini_runtime/bin/python -m harness.run_mini --output .local/run --jobs 4
.venv/bin/python -m harness.analyze_results .local/run
```
