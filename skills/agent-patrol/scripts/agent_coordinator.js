/* In Code Mode inject the reviewed common module. Node uses the matching installed sibling. */
"use strict";

function loadCommon() {
  if (module.conversationBatch) return module.conversationBatch;
  if (typeof require !== "function") throw new Error("请先加载同版 conversation-management/scripts/conversation_batch.js");
  const path = require("node:path");
  const parent = path.resolve(__dirname, "../..");
  const root = path.basename(parent) === "coordination" && path.basename(path.dirname(parent)) === "agent"
    ? path.resolve(parent, "../../conversation") : parent;
  return require(path.join(root, "conversation-management/scripts/conversation_batch.js"));
}
const common = loadCommon();
const {inspectTargets, validateBatch, helpers: {splitTargetKey, parse, keyFor}} = common;

// Keep original project locations, including pending claims.
function legacyOptions(options) {
  const {repo} = options;
  return {scriptDirectory: repo + "/scripts", stateDirectory: repo + "/.tmp/agent-coordinator",
    allowQualifiedResume: true, ...options, checkPinned};
}

function localJournal(tools, options) {
  return common.localJournal(tools, legacyOptions(options));
}

async function checkPinned(tools) {
    const data = parse(await tools.mcp__codex_app__list_threads({mode: "recent", limit: 50}));
    const keys = data.sections?.find(section => section.sectionId === "pinned")?.itemKeys;
    if (!Array.isArray(keys)) throw new Error("派发前未取得实时置顶范围");
    if (!Array.isArray(keys) || !Array.isArray(data.pinnedThreads)) throw new Error("派发前未取得实时置顶元数据");
    const roster = new Map();
    const duplicateMetadata = new Set();
    for (const row of data.pinnedThreads) {
      const key = keyFor(row);
      if (!key) continue;
      if (roster.has(key)) duplicateMetadata.add(key);
      else roster.set(key, row);
    }
    const currentCounts = new Map();
    for (const itemKey of keys) {
      if (typeof itemKey !== "string" || !itemKey.startsWith("codex:thread:")) continue;
      const key = itemKey.slice("codex:thread:".length);
      currentCounts.set(key, (currentCounts.get(key) ?? 0) + 1);
    }
    return new Map([...currentCounts].map(([key, count]) => [key,
      count > 1 ? "duplicate-key" : duplicateMetadata.has(key) ? "duplicate-metadata" : roster.has(key) ? "verified" : "missing-metadata"]));
}

function dispatchBatch(tools, context, batch, options) {
  return common.dispatchBatch(tools, context, batch, {allowQualifiedResume: true, ...options, checkPinned});
}

function dispatchExplicitCodeMode(tools, options) {
  return common.dispatchExplicitCodeMode(tools, legacyOptions(options));
}

function cacheTargetPath(targetKey) {
  const identity = splitTargetKey(targetKey);
  if (!identity) throw new Error("缓存目标身份无效");
  // Host namespaces may use colons. `~` is excluded by HOST_ID, so this is
  // injective; the thread ID remains a separate, bounded filename component.
  return `${identity.hostId.replaceAll(":", "~")}/${identity.threadId}.json`;
}

function utf8Base64(text) {
  const bytes = [];
  for (let i = 0; i < text.length; i++) {
    let code = text.charCodeAt(i);
    if (code >= 0xd800 && code <= 0xdbff) {
      const next = text.charCodeAt(i + 1);
      if (next >= 0xdc00 && next <= 0xdfff) {
        code = 0x10000 + ((code - 0xd800) << 10) + (next - 0xdc00);
        i++;
      } else code = 0xfffd;
    } else if (code >= 0xdc00 && code <= 0xdfff) code = 0xfffd;
    if (code < 0x80) bytes.push(code);
    else if (code < 0x800) bytes.push(0xc0 | (code >> 6), 0x80 | (code & 0x3f));
    else if (code < 0x10000) bytes.push(0xe0 | (code >> 12), 0x80 | ((code >> 6) & 0x3f), 0x80 | (code & 0x3f));
    else bytes.push(0xf0 | (code >> 18), 0x80 | ((code >> 12) & 0x3f), 0x80 | ((code >> 6) & 0x3f), 0x80 | (code & 0x3f));
  }
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  let output = "";
  for (let i = 0; i < bytes.length; i += 3) {
    const a = bytes[i], hasB = i + 1 < bytes.length, hasC = i + 2 < bytes.length;
    const b = hasB ? bytes[i + 1] : 0, c = hasC ? bytes[i + 2] : 0;
    output += alphabet[a >> 2] + alphabet[((a & 3) << 4) | (b >> 4)] +
      (hasB ? alphabet[((b & 15) << 2) | (c >> 6)] : "=") + (hasC ? alphabet[c & 63] : "=");
  }
  return output;
}

// Pinned is the current roster, not a historic Dashboard selection.
async function inspectPinned(tools, {excludeKeys = [], ...options} = {}) {
  const data = parse(await tools.mcp__codex_app__list_threads({mode: "recent", limit: 50}));
  const section = data.sections?.find(row => row.sectionId === "pinned");
  if (!section || !Array.isArray(section.itemKeys) || !Array.isArray(data.pinnedThreads))
    throw new Error("实时置顶范围或元数据未取得");
  const blocked = new Set(excludeKeys);
  const issues = [];
  const listedKeys = [];
  const seen = new Set();
  const duplicateKeys = new Set();
  for (const itemKey of section.itemKeys) {
    if (typeof itemKey !== "string" || !itemKey.startsWith("codex:thread:")) continue;
    const key = itemKey.slice("codex:thread:".length);
    if (!splitTargetKey(key)) { issues.push({item_key: itemKey, reason: "invalid-thread-key"}); continue; }
    if (seen.has(key)) { duplicateKeys.add(key); issues.push({target_key: key, reason: "duplicate-thread-key"}); continue; }
    seen.add(key);
    listedKeys.push(key);
  }
  const roster = new Map();
  const duplicateMetadata = new Set();
  for (const row of data.pinnedThreads) {
    const key = keyFor(row);
    if (!key) continue;
    if (roster.has(key)) duplicateMetadata.add(key);
    else roster.set(key, row);
  }
  const targets = [];
  const excluded = [];
  for (const key of listedKeys) {
    if (blocked.has(key)) { excluded.push(key); continue; }
    if (duplicateKeys.has(key)) continue;
    const row = roster.get(key);
    if (!row || duplicateMetadata.has(key)) {
      issues.push({target_key: key, reason: !row ? "missing-metadata" : "duplicate-metadata"});
      continue;
    }
    targets.push({hostId: row.hostId, threadId: row.id});
  }
  const previousRows = new Map([
    ...(options.previous?.conversations ?? []),
    ...Object.values(options.previous?.retained_checkpoints ?? {}),
  ].map(row => [row.target_key, row]));
  const placeholders = [];
  for (const issue of issues) {
    if (!issue.target_key || !["missing-metadata", "duplicate-metadata", "duplicate-thread-key"].includes(issue.reason)) continue;
    const previous = previousRows.get(issue.target_key);
    if (previous) placeholders.push({...previous, selected: true, status: "unknown", host_state: issue.reason,
      updated_at: null, snippets: [], complete: false, result: "unknown",
      reason: "当前置顶项的元数据不完整或重复；保留原断点，待下轮复核"});
  }
  const activeListed = new Set(listedKeys);
  const retained_checkpoints = Object.fromEntries([...previousRows]
    .filter(([key]) => !activeListed.has(key) || blocked.has(key))
    .map(([key, row]) => [key, {...row, selected: false,
      retained_reason: blocked.has(key) ? "caller-excluded" : "not-currently-pinned"}]));
  const prior = {conversations: [...previousRows.values()]};
  const context = targets.length
    ? await inspectTargets(tools, targets, {...options, previous: prior})
    : {schema: "dashboard-agent-context/v1", source: "explicit-targets",
      round_id: "explicit-" + new Date().toISOString(), checked_at: new Date().toISOString(),
      selection_revision: 0, scope_revision: 0, conversations: []};
  const conversations = [...context.conversations, ...placeholders];
  return {...context, conversations, selected_count: conversations.length,
    status_covered: conversations.filter(row => row.status !== "unknown").length,
    window_complete: !issues.length && conversations.every(row => row.window_complete === true),
    history_complete: !issues.length && conversations.length > 0 && conversations.every(row => row.history_complete === true),
    retained_checkpoints, scope_source: "live-pinned", scope_complete: issues.length === 0,
    scope_issues: issues, excluded_keys: excluded};
}

async function dispatchCodeMode(tools, {
  repo, scope, ledger, python,
  scriptDirectory = `${repo}/scripts`,
  stateDirectory = `${repo}/.tmp/agent-coordinator`,
  context, batch, mode = "dry_run", ...options
}) {
  if (!context?.receipt) throw new Error("缺少上一轮 JSON 上下文的已读回执");
  const quote = (value) => `'${value.replaceAll("'", "''")}'`;
  const loaded = await tools.exec_command({cmd: `Get-Content -Raw -Encoding utf8 -LiteralPath ${quote(`${scriptDirectory}/patrol_batch.js`)}`,
    workdir: repo, max_output_tokens: 30000});
  if (loaded.exit_code !== 0) throw new Error(loaded.output);
  const moduleRecord = {exports: {}};
  new Function("module", loaded.output)(moduleRecord);
  const verified = await moduleRecord.exports.runCodeMode(tools, {repo, scope, ledger, python, receipt: context.receipt});
  if (verified.current !== true || verified.receipt?.round_id !== context.round_id ||
      verified.receipt?.selection_revision !== context.selection_revision)
    throw new Error("读取范围或当轮回执已变化，停止派发；请重新采集 JSON 上下文");
  if (mode === "dry_run") return dispatchBatch(tools, context, batch, {mode, ...options});
  return dispatchBatch(tools, context, batch, {mode, ...options,
    journal: mode === "send" ? await localJournal(tools, {repo, python, scriptDirectory, stateDirectory}) : null});
}

// All target projections use independent files; only this caller merges the shared context once.
async function runIncrementalCodeMode(tools, {repo, cacheDirectory = `${repo}/.tmp/agent-coordinator/incremental`,
  excludeKeys = [], reset = false, ...options}) {
  const quote = value => `'${value.replaceAll("'", "''")}'`;
  const cache = `${cacheDirectory}/context.json`;
  let previous;
  if (!reset) {
    const result = await tools.exec_command({
      cmd: `if (Test-Path -LiteralPath ${quote(cache)}) { Get-Content -Raw -Encoding utf8 -LiteralPath ${quote(cache)} } else { 'null' }`,
      workdir: repo, max_output_tokens: 120000,
    });
    if (result.exit_code !== 0) throw new Error(result.output);
    previous = JSON.parse(result.output.trim().replace(/^\uFEFF/, ""));
  }
  const write = async (path, data) => {
    const temporary = `${path}.${Date.now()}-${Math.random().toString(36).slice(2)}.tmp`;
    const encoded = utf8Base64(JSON.stringify(data));
    const chunkSize = 12000;
    for (let offset = 0; offset < encoded.length; offset += chunkSize) {
      const chunk = encoded.slice(offset, offset + chunkSize);
      const cmd = offset === 0
        ? `$p=${quote(temporary)}; New-Item -ItemType Directory -Force -Path (Split-Path -Parent $p) | Out-Null; [IO.File]::WriteAllBytes($p,[Convert]::FromBase64String('${chunk}'))`
        : `$p=${quote(temporary)}; $s=[IO.File]::Open($p,[IO.FileMode]::Append,[IO.FileAccess]::Write,[IO.FileShare]::None); try { $b=[Convert]::FromBase64String('${chunk}'); $s.Write($b,0,$b.Length) } finally { $s.Dispose() }`;
      const result = await tools.exec_command({cmd, workdir: repo, max_output_tokens: 1000});
      if (result.exit_code !== 0) throw new Error(`缓存临时写入失败：${path}：${result.output}`);
    }
    const moved = await tools.exec_command({
      cmd: `Move-Item -Force -LiteralPath ${quote(temporary)} -Destination ${quote(path)}`,
      workdir: repo, max_output_tokens: 1000,
    });
    if (moved.exit_code !== 0) throw new Error(`缓存替换失败：${path}：${moved.output}`);
  };
  const targetWriteErrors = [];
  const context = await inspectPinned(tools, {...options, previous, excludeKeys, onUpdate: async row => {
    // A target can complete and update while other targets are still being read.
    // Clear a prior persistence error before serialization; a failed rewrite below
    // will attach the new failure to both this row and the aggregate context.
    delete row.persistence_error;
    try {
      await write(`${cacheDirectory}/targets/${cacheTargetPath(row.target_key)}`, row);
    } catch (error) {
      row.persistence_error = String(error.message ?? error).slice(0, 500);
      targetWriteErrors.push({target_key: row.target_key, error: row.persistence_error});
    }
    if (options.onUpdate) await options.onUpdate(row);
  }});
  const readComplete = context.scope_complete === true && context.conversations.every(row => row.complete === true);
  let aggregateWriteError = null;
  context.read_complete = readComplete;
  context.persistence = {complete: targetWriteErrors.length === 0,
    target_write_errors: targetWriteErrors, aggregate_write_error: null};
  context.persistence_complete = targetWriteErrors.length === 0;
  context.complete = readComplete && context.persistence_complete;
  context.cache_path = cache;
  try {
    await write(cache, context);
  } catch (error) {
    aggregateWriteError = String(error.message ?? error).slice(0, 500);
    context.persistence.aggregate_write_error = aggregateWriteError;
    context.persistence.complete = false;
    context.persistence_complete = false;
    context.complete = false;
  }
  return context;
}

module.exports = {localJournal, runIncrementalCodeMode, inspectPinned, inspectTargets, validateBatch, dispatchBatch, dispatchCodeMode, dispatchExplicitCodeMode};
