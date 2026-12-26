---
name: conversation-title
description: Use when the user asks to name, rename, or standardize the current conversation title, including Chinese requests such as “为当前对话命名” or “按规范重命名”; also covers bulk standardizing historical conversations when the user explicitly asks for it. Works in both WorkBuddy and Codex.
---

# 对话标题格式化

当用户要求为**当前对话**命名、重命名或统一标题格式时，使用此 skill。命名规范在两个平台一致，仅取会话标识与写回的方式不同。

## 第一步：判断运行平台

| 平台 | 判据 |
| --- | --- |
| WorkBuddy | 环境变量 `CODEBUDDY_SESSION_ID`（或 `CLAUDE_SESSION_ID`、`CODEBUDDY_CONFIG_DIR`）存在 |
| Codex | 注入了 `<conversation-title-context>`，或存在 `CODEX_HOME` / `CODEX_THREAD_ID` |

两个判据都读不到时，不要猜测平台，也不要用另一个平台的会话标识去顶替；直接向用户说明无法确定当前对话身份，然后停止。

## 第二步：读取会话标识与创建时间

**WorkBuddy** — 会话标识由环境注入，无需用户提供：

```bash
node "$HOME/.workbuddy/skills/conversation-title/scripts/session-title.mjs" --created-at
```

返回 `{ sessionId, cwd, createdAtMs, createdAt, date, currentTitle }`。`date` 已经是 Asia/Shanghai 时区下的 `YYYYMMDD`，直接用作标题前缀。不得用 `updated_at` 代替 `created_at` 推导日期。

**Codex** — 从环境变量 `CODEX_THREAD_ID` 获取当前会话 ID，再查创建时间：

```bash
node "${CODEX_HOME:-$HOME/.codex}/skills/conversation-title/scripts/thread-title.mjs" --thread-id "$CODEX_THREAD_ID" --created-at
```

脚本保留原始 `createdAt`，识别 Unix 秒或毫秒，返回统一的 `createdAtMs` 和上海时区的 `date`（YYYYMMDD）。直接使用 `date`，不用更新时间或执行日期。

## 第三步：拟定标题

从这 8 个类型中择一：`功能`、`设计`、`修复`、`优化`、`发布`、`探索`、`文档`、`研究`。

主题要求：

- 简洁具体，落在本次任务的实质上，通常 6–20 个汉字。
- 不重复项目名称，不堆砌关键词，不照抄整条用户消息。
- 单行，无换行；整体不超过 120 字符。

格式：`YYYYMMDD｜类型｜主题`

## 第四步：写回标题

**WorkBuddy**

```bash
node "$HOME/.workbuddy/skills/conversation-title/scripts/session-title.mjs" --name 'YYYYMMDD｜类型｜主题'
```

该脚本只更新 `sessions.custom_title`（用户自定义标题，显示优先级高于自动生成的 `title`）。它不触碰 `title`、`updated_at`、`last_activity_at`、`status` 或任何其他会话。写回前会在一个写事务内确认目标会话存在且未删除，写回后立即复核落库结果。

**Codex**

```bash
node "${CODEX_HOME:-$HOME/.codex}/skills/conversation-title/scripts/thread-title.mjs" --thread-id "$CODEX_THREAD_ID" --name '<标题>'
```

该脚本通过短生命周期的 stdio App Server 更新该 `thread-id` 的用户可见标题。

## 批量模式

只在用户**本轮明确要求**统一历史对话标题时启用。自动化提示词里写了「识别哪些对话缺少标题并统一格式化」，就算明确要求；用户只是没给自己的对话起名，不算。

**判断口径**：用户说「给历史对话补标题」「把所有对话统一格式」「我不是早就提了吗」，都是在授权。此时不要再以「只处理当前对话」为由回退——那会把已经表达过的需求当成没表达过。

硬约束：

1. **只填空缺**：仅处理 `custom_title` 为空的会话。已有 `custom_title` 的一律跳过，那是用户手动命名过的，覆盖即丢失意图。
2. **日期逐条取自 `created_at`**（Asia/Shanghai），不是运行日；同一天创建的会话前缀相同。
3. **主题来自正文**：读 `~/.workbuddy/projects/<路径编码>/<sessionId>.jsonl`，取用户提问与助手结论推主题，不要照抄平台自动标题。自动化触发的会话，主题取它执行的自动化任务。
4. **先备份，再演练，最后落库**：用 sqlite 在线备份出副本；演练要打在**副本的另一份拷贝**上，不要拿备份文件本身演练——演练会把它改成变更后状态，备份就失去回滚价值。
5. **写入仍走脚本**：逐条 `session-title.mjs --session-id <id> --db <库> --name '<标题>'`，不手写 SQL。
6. **留回滚清单**：写入前记录每条的旧 `custom_title`（为空则记 null），落成 JSON。
7. **写完复核**：统计符合 `^\d{8}｜类型｜主题$` 的条数应为全量，并逐条确认 `custom_title` 等于计划值。

风格对齐既有标题：主题 6–20 个汉字，并列动宾用「与」「及」连接；夹拉丁术语时按需留空格（如 `TensorBoard 空白无数据`）；同一自动化的多次运行可共用同一主题，靠日期前缀区分。

拟题前先查同日前缀下已有的 `custom_title`，避免与当天另一条同题会话撞名（同一任务常在两分钟内开两个会话，一个中断、一个重做）。撞名时用「初稿」「重做」等后缀区分。

## 边界

- 默认只改当前对话的标题。不改项目名称、归属、排序、置顶、归档、内容；批量模式例外，且仅限标题字段。
- 不手写 SQL、不直接读写平台存储；WorkBuddy 侧的存储写入一律经由 `session-title.mjs` 完成。
- 无法可靠取得创建时间，或无法可靠判断类型与主题时，不改名；向用户简要说明原因后停止。
- 脚本报「找不到会话」时停止，不要改用同一目录下的其他会话顶替。
- 标题改动写入本地库。界面若未立即刷新，切换一次会话或重新打开对话列表即可看到。
- 批量整理历史对话需要用户明确要求；未获授权时只处理当前对话。
