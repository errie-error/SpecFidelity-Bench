# 题目格式与评分

每道题位于 `tasks/eng_e<层级>_<领域编号>_<名称>/`。评测时，Agent 接收 `prompt.md`，仅能访问独立的 `workspace/` 副本。

| 层级 | 评测目标 |
|---|---|
| L1 | 从分散的文档中提取边界条件 |
| L2 | 按优先级处理规范冲突与局部覆盖 |
| L3 | 遵守接口、异常和资源约束 |
| L4 | 迁移数据或接口，保持已有行为 |
| L5 | 跨模块完成业务流程，保证状态一致 |

## 单题目录

| 路径 | 内容 |
|---|---|
| `task_meta.json` | 题号、领域、层级、规范来源、允许修改的文件和复核状态 |
| `prompt.md` | 任务目标、入口和自测命令 |
| `workspace/` | `PLAN.md`、`docs/`、`src/` 和 `tests_public/` |
| `eval/` | 隐藏测试、超时和文件保护配置 |
| `solution/` | 参考解、测试依据、文档依赖和错误变体 |

## 判分

公开与隐藏用例全部通过，且只修改允许的文件，记为通过。隐藏用例按主目标标记为 `retrieval`（信息提取）、`core_logic`（核心逻辑）、`plan_contract`（规范契约）或 `regression`（兼容性）。

出题自检要求：起始代码通过公开测试且至少一个隐藏断言失败；参考解在两个独立工作区全部通过；每个错误变体通过公开测试，并被指定的隐藏用例拦截。

## 互审

先读题面与工作区，写出规则优先级、边界条件和修改范围。再对照 `solution/traceability.md` 检查每条断言的依据，确认等价实现能通过。用 `harness/validate_tasks.py --task <题号>` 复测。

[题目清单与指纹](../reports/engineering_manifest.csv) · [规范与测试映射](../reports/engineering_dependencies.csv)
