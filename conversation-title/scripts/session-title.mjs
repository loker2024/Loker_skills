#!/usr/bin/env node
// WorkBuddy 侧对话标题读写脚本。
// 读取：当前会话的创建时间（用于生成 YYYYMMDD 日期前缀）。
// 写入：当前会话的用户自定义标题（sessions.custom_title）。
//
// 只经由本脚本改动 WorkBuddy 会话标题，不要手工执行 SQL。

import process from "node:process";
import { existsSync } from "node:fs";
import path from "node:path";

const UUID_RE = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
const TITLE_MAX = 120;

const args = process.argv.slice(2);
let sessionId;
let dbPath;
let name;
let readCreatedAt = false;

for (let index = 0; index < args.length; index += 1) {
  const value = args[index];
  if (value === "--session-id") {
    sessionId = args[index + 1];
    index += 1;
  } else if (value === "--db") {
    dbPath = args[index + 1];
    index += 1;
  } else if (value === "--name") {
    name = args[index + 1];
    index += 1;
  } else if (value === "--created-at") {
    readCreatedAt = true;
  } else {
    fail(`unknown argument: ${value}`);
  }
}

if (readCreatedAt === (name !== undefined)) {
  fail("choose exactly one of --created-at or --name");
}

if (sessionId === undefined) {
  sessionId = process.env.CODEBUDDY_SESSION_ID || process.env.CLAUDE_SESSION_ID;
  if (!sessionId) {
    fail(
      "no session id available: CODEBUDDY_SESSION_ID is unset, so the current conversation cannot be identified. Pass --session-id explicitly or abort.",
    );
  }
}
if (!UUID_RE.test(sessionId)) {
  fail(`session id is not a WorkBuddy conversation id: ${sessionId}`);
}

if (dbPath === undefined) {
  const configDir =
    process.env.CODEBUDDY_CONFIG_DIR || process.env.WORKBUDDY_CONFIG_DIR || path.join(process.env.HOME ?? "", ".workbuddy");
  dbPath = path.join(configDir, "workbuddy.db");
}
if (!existsSync(dbPath)) {
  fail(`WorkBuddy database not found: ${dbPath}`);
}

if (name !== undefined) {
  name = name.trim();
  if (!name) {
    fail("--name must be a non-empty title");
  }
  if (name.length > TITLE_MAX) {
    fail(`--name must be at most ${TITLE_MAX} characters (got ${name.length})`);
  }
  if (/[\r\n\u0000]/.test(name)) {
    fail("--name must be a single-line title");
  }
}

// node:sqlite 目前仍是实验特性，会向 stderr 打 ExperimentalWarning；
// 在加载前临时屏蔽，保证 stdout 之外没有噪声。
process.emitWarning = () => {};

let DatabaseSync;
try {
  ({ DatabaseSync } = await import("node:sqlite"));
} catch (error) {
  fail(`this Node runtime has no node:sqlite support: ${error instanceof Error ? error.message : String(error)}`);
}

let db;
try {
  db = new DatabaseSync(dbPath);
} catch (error) {
  fail(`cannot open WorkBuddy database: ${error instanceof Error ? error.message : String(error)}`);
}

try {
  db.exec("PRAGMA busy_timeout = 5000");

  const row = db
    .prepare(
      "SELECT id, cwd, title, custom_title, created_at, updated_at FROM sessions WHERE id = ? AND deleted_at IS NULL",
    )
    .get(sessionId);

  if (!row) {
    fail(
      `no live WorkBuddy conversation found for id ${sessionId}; refusing to guess. Verify CODEBUDDY_SESSION_ID or pass --session-id.`,
    );
  }

  if (!Number.isInteger(row.created_at) || row.created_at <= 0) {
    fail(`session ${sessionId} has no valid created_at; refusing to derive a date.`);
  }

  const createdAtMs = row.created_at;
  const date = formatShanghaiDate(createdAtMs);

  if (readCreatedAt) {
    process.stdout.write(
      `${JSON.stringify({
        platform: "workbuddy",
        sessionId: row.id,
        cwd: row.cwd,
        createdAtMs,
        createdAt: new Date(createdAtMs).toISOString(),
        date,
        currentTitle: row.custom_title ?? row.title ?? null,
      })}\n`,
    );
  } else {
    db.exec("BEGIN IMMEDIATE");
    try {
      db.prepare("UPDATE sessions SET custom_title = ? WHERE id = ?").run(name, row.id);
      db.exec("COMMIT");
    } catch (error) {
      try {
        db.exec("ROLLBACK");
      } catch {
        /* 回滚失败时保留原始错误 */
      }
      throw error;
    }

    const after = db.prepare("SELECT custom_title FROM sessions WHERE id = ?").get(row.id);
    if (after?.custom_title !== name) {
      fail("title update did not persist; the database may be locked by the app");
    }

    process.stdout.write(
      `${JSON.stringify({
        platform: "workbuddy",
        sessionId: row.id,
        date,
        name: after.custom_title,
        previousGeneratedTitle: row.title ?? null,
      })}\n`,
    );
  }
} catch (error) {
  fail(error instanceof Error ? error.message : String(error));
} finally {
  try {
    db?.close();
  } catch {
    /* 关闭失败不影响结果 */
  }
}

function formatShanghaiDate(milliseconds) {
  // en-CA 输出 YYYY-MM-DD，去掉分隔符即为规范要求的日期前缀。
  const formatted = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Shanghai",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date(milliseconds));
  return formatted.replace(/-/g, "");
}

function fail(message) {
  process.stderr.write(`conversation-title: ${message}\n`);
  process.exit(1);
}
