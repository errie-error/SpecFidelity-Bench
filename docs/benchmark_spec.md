# 双赛道题目格式与评分

Track 1 Engineering 使用 `eng_e<层>_<序号>_<名称>`，Track 2 Research 使用 `res_r<层>_<序号>_<名称>`。各赛道每层 5 题，共 50 个独立工作区。工程题每层覆盖五个工程领域，研究题每层从 LLM、RL 和具身智能中选取五个案例。

| 层级 | 工程 | 研究 |
|---|---|---|
| L1 | 汇总分散的边界条件 | 合并正文、附录与参数表 |
| L2 | 解决优先级与局部覆盖 | 多跳检索并追踪版本演进 |
| L3 | 遵守接口、异常与资源约束 | 按勘误和覆盖规则兑现契约 |
| L4 | 迁移接口或数据并保持兼容 | 集成框架，保持已有调用行为 |
| L5 | 跨模块流程与状态一致性 | 端到端复现微型实验 |

## 信息边界

Agent 接收 `prompt.md` 及 `workspace/` 的独立副本。工作区含 `PLAN.md`、`docs/`、`src/`、`tests_public/` 和可选的 `data/`。模型工具离线运行。原生 CLI 可联网，但看不到题库目录。评分器在干净副本中只接收允许修改的源文件，并单独挂载 `eval/`。参考解、条款映射与错误变体位于作者专用的 `solution/`。

`task_meta.json` 记录题号、作者、复核人、版本、领域、难度及文件权限。`source_refs` 给出判分依据，`distractor_refs` 列出可见但不作为判分依据的干扰材料。两者互斥，合并后恰好覆盖 PLAN 和 docs。每份依据通过 `solution/dependencies.json` 对应具体隐藏测试，`traceability.md` 说明断言来源。研究题的论文和仓库链接用于溯源，答题无需外部检索。

## 三道验证门槛

先检查矩阵、元数据、受保护文件和离线依赖，再用固定种子和独立副本运行。

1. 起始代码通过全部公开测试，至少一个隐藏断言失败。
2. 参考解两次通过全部测试，收集到的用例及标签保持一致。
3. 每题至少三个语法树不同的错误变体，覆盖至少三个目标测试。每个变体通过公开测试，并在指定隐藏测试触发断言或显式失败。导入错误、崩溃和跳过不能充当反例。

每个隐藏 pytest 用例只有一个诊断标签。每题至少覆盖两个标签，主标签随层级固定。

| 标签 | 测量内容 | 主层级 |
|---|---|---|
| retrieval | 分散信息、例外和版本检索 | L1、L2 |
| core_logic | 算法、数值与状态转换 | L5 |
| plan_contract | 计划优先级、接口和资源契约 | L3 |
| regression | 已有行为和兼容性 | L4 |

## 评分与复现

`manifest.json` 记录入选题目和 SHA-256，`run_config.json` 记录运行参数。每题的 `per_task/<id>/` 下保存轨迹（`trajectory.jsonl` 或 `mini.traj.json`）、`agent_diff.patch`、`pytest.log` 和 `eval_report.json`。

- 主指标 `tasks` 要求最终工作区所有公开和隐藏测试通过、pytest 正常退出、无探针错误且无越界改动。`submitted_tasks` 使用相同分母，分子额外要求 `stop == "Submitted"`。用满步数的 `LimitsExceeded` 按最终工作区评分。截断响应计入 `length_stops` 和调用预算，舍弃该轮命令，按 Agent 的格式错误机制恢复。
- `hidden_cases` 按隐藏 pytest 用例计数，参数化实例分别计数。诊断、挑战组按用例统计，层级、领域和难度按题统计。未观测的分组显示为空。总耗时包含评分，Agent 耗时单列。
- 同一题集重复 k 次时，pass@1 为全部题次中通过的比例，pass^k 为连续 k 次均通过的题目比例。执行错误单列并计为失败，需排查后再发布结果。
- `harness.replay_mini` 核对题目指纹、补丁和逐例判分。`harness.checkpoint_eval` 回放工具操作，核对最终补丁和判分后输出各轮次指标。`harness.analyze_results` 校验轨迹、用量和用例数量。命令见 [README](../README.md)。

### 五阶段检查点

科研检查点题按接口契约、公式忠实度、数值稳定性、组合状态、压力测试分为 CP1–CP5。隐藏测试中的运行时数值警告、复数转换警告及全局 NumPy 随机状态变动计为失败。

每阶段 `assertions` 按用例计，`tasks` 表示该阶段全部用例通过，`cumulative_tasks` 要求从 CP1 到该阶段连续通过。`checkpoint_level` 是连续通过的阶段数。例如只在 CP2 失败时，CP3 可独立通过，累计等级仍为 1。分母只包括设有检查点的题。

## 交叉复核清单

- [ ] 隐去参考解，独立列出规则优先级、边界、可修改文件与干扰来源。
- [ ] 逐项检查断言依据与等价实现，确认论文摘录、勘误和实验种子足够复现。
- [ ] 检查错误变体的失败原因及公开测试，排除偶然崩溃与答案泄漏。
- [ ] 在独立副本执行 `harness.validate_tasks --task <题号>`，在 PR 中记录条款、反例和复测结论。

[工程清单](../reports/engineering_manifest.csv) · [工程映射](../reports/engineering_dependencies.csv) · [研究清单](../reports/research_manifest.csv) · [研究映射](../reports/research_dependencies.csv)
