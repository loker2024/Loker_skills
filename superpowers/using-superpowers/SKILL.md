---
name: using-superpowers
description: 用户指定 Superpowers 或需要为复杂开发任务选择多项流程技能时使用。简单问答、单点修改和只读核对按用户要求直接处理。
license: MIT
metadata:
  version: "1.0.0"
  hermes:
    tags: [meta, getting-started]
---

# 选择开发流程

先读适用的项目规则，核实当前任务、用户已做的决定和工作区现状。只启用用户点名或本次确有帮助的技能。用户使用中文、仓库含中文或工具可用，都不能单独决定启用整套流程。

| 任务 | 选择 |
|---|---|
| 需求仍有关键设计取舍 | brainstorming，先查能从现场回答的问题 |
| 多阶段设计与实施 | 需要计划时用 writing-plans，已有计划用 executing-plans |
| 故障定位 | systematic-debugging，先找证据，修复后复测 |
| 需要独立复核、处理审查反馈 | 分别用 requesting-code-review、receiving-code-review |
| 明确指定中文审查模板、Git 平台、提交风格或文档规范 | 按需选择 chinese-code-review、chinese-git-workflow、chinese-commit-conventions 或 chinese-documentation |

按当前环境列出的真实技能名和工具执行，旧文档的 `superpowers:` 前缀仅表示所属系列。Codex 参见 [工具映射](references/codex-tools.md)，其他平台按需查同目录下对应说明。

单点修改直接核对、实施和验证。只读任务保持只读。已有明确要求或授权时继续执行，不重复审批。只在关键输入缺失、存在实质分歧或确需额外授权时询问，同时推进独立部分。

需要隔离时才创建工作树。并行有益且当前指令允许时才分派任务，明确文件边界和验收方式。提交、推送、发布和破坏性操作需要对应授权，示例命令不授予权限。只暂存相关路径，保留用户已有改动。
