/* Run through Code Mode. Reads a verified context batch and can dry-run or dispatch messages. */
"use strict";

const ID = /^[a-zA-Z0-9_-]{1,128}$/;
const KEY = /^[a-zA-Z0-9_.:/-]{1,200}$/;
const HOST_ID = /^(?=.{1,128}$)[A-Za-z0-9_][A-Za-z0-9_.-]*(?::[A-Za-z0-9_][A-Za-z0-9_.-]*)*$/;
const MAX_CONCURRENCY = 32;
const MAX_PROMPT_CHARS = 8000;
const MARKER = (taskKey, stageId) => `[dashboard-task:${taskKey}|stage:${stageId}]`;

function splitTargetKey(targetKey) {
  if (typeof targetKey !== "string") return null;
  const separator = targetKey.lastIndexOf(":");
  if (separator < 1) return null;
  const hostId = targetKey.slice(0, separator), threadId = targetKey.slice(separator + 1);
  return HOST_ID.test(hostId) && ID.test(threadId) ? {hostId, threadId} : null;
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

function parse(result) {
  if (result?.isError) throw new Error("Codex conversation read failed");
  const item = result?.content?.find((entry) => entry.type === "text");
  if (!item) throw new Error("Codex conversation read returned no JSON");
  return JSON.parse(item.text);
}

function keyFor(thread) {
  return thread?.kind === "codex" && HOST_ID.test(thread.hostId ?? "") && ID.test(thread.id ?? "")
    ? `${thread.hostId}:${thread.id}` : null;
}

function itemText(item) {
  if (item?.type === "userMessage")
    return (item.content ?? []).filter((entry) => entry.type === "text").map((entry) => entry.text).join(" ");
  if (item?.type === "agentMessage" && ["commentary", "final_answer"].includes(item.phase)) return item.text ?? "";
  return "";
}

async function mapParallel(rows, work, concurrency = 6) {
  if (!Number.isInteger(concurrency) || concurrency < 1 || concurrency > MAX_CONCURRENCY)
    throw new Error("并发数必须在1至32之间");
  const output = new Array(rows.length);
  let next = 0;
  await Promise.all(Array.from({length: Math.min(concurrency, rows.length)}, async () => {
    while (next < rows.length) {
      const index = next++;
      output[index] = await work(rows[index], index);
    }
  }));
  return output;
}

function chronologicalTurns(data) {
  const turns = [...(data.turns ?? [])];
  return data.page?.order === "oldest_first" ? turns : turns.reverse();
}

function validSourceVersion(value) {
  return Number.isFinite(value) && value >= 0;
}

function checkedCursor(page, cursorKey) {
  if (page == null) return null;
  if (typeof page !== "object" || Array.isArray(page)) throw new Error("分页元数据无效");
  const cursor = page[cursorKey] ?? null;
  if (cursor !== null && (typeof cursor !== "string" || !cursor.trim())) throw new Error("分页游标无效");
  if (Object.prototype.hasOwnProperty.call(page, "hasMore") &&
      (typeof page.hasMore !== "boolean" || page.hasMore !== (cursor !== null)))
    throw new Error("分页hasMore与后续游标不一致");
  return cursor;
}

function validateReadPagination(data) {
  checkedCursor(data.page, "nextCursor");
  if (data.page?.order != null && !["oldest_first", "newest_first"].includes(data.page.order))
    throw new Error("分页顺序无效");
  if (data.turns != null && !Array.isArray(data.turns)) throw new Error("分页回合列表无效");
  for (const turn of data.turns ?? []) checkedCursor(turn, "nextItemCursor");
  if (Object.prototype.hasOwnProperty.call(data, "items") || Object.prototype.hasOwnProperty.call(data, "nextItemCursor"))
    checkedCursor(data, "nextItemCursor");
}

function latestTurnMetadata(data) {
  const turn = chronologicalTurns(data).at(-1);
  return turn ? {id: turn.id ?? null, status: turn.status ?? null,
    error_known: Object.prototype.hasOwnProperty.call(turn, "error"),
    error: turn.error == null ? null : "present",
    started_at: turn.startedAt ?? null, completed_at: turn.completedAt ?? null} : null;
}

function completedTurn(turn) {
  return ID.test(turn?.id ?? "") && turn.status === "completed" &&
    turn.error_known === true && turn.error === null &&
    Number.isFinite(turn.started_at) && Number.isFinite(turn.completed_at) &&
    turn.started_at >= 0 && turn.completed_at >= turn.started_at;
}

function noActiveFlags(status) {
  return status?.activeFlags == null || (Array.isArray(status.activeFlags) && status.activeFlags.length === 0);
}

function observeThread(observed, thread, turn) {
  if (observed.updated_at !== thread.updatedAt) observed.latest_turn = null;
  Object.assign(observed, {host_state: thread.status?.type ?? null, updated_at: thread.updatedAt ?? null});
  if (turn !== undefined) observed.latest_turn = turn;
}

function resumeEligibility(thread, turn, complete) {
  const targetKey = keyFor(thread);
  const eligible = complete === true && thread?.hostId === "local" && targetKey !== null &&
    thread.status?.type === "notLoaded" &&
    noActiveFlags(thread.status) &&
    validSourceVersion(thread.updatedAt) && completedTurn(turn);
  return {kind: "local_not_loaded_terminal", eligible, target_key: targetKey,
    updated_at: thread?.updatedAt ?? null, latest_turn_id: turn?.id ?? null,
    read_at: new Date().toISOString()};
}

function qualifiedResume(snapshot) {
  const proof = snapshot?.resume_eligibility;
  return snapshot?.status === "unknown" && snapshot.host_state === "notLoaded" &&
    snapshot.complete === true && !snapshot.checkpoint?.pending && proof?.eligible === true &&
    snapshot.body_pagination_checked === true &&
    proof.kind === "local_not_loaded_terminal" && proof.target_key === snapshot.target_key &&
    splitTargetKey(snapshot.target_key)?.hostId === "local" &&
    validSourceVersion(snapshot.updated_at) && proof.updated_at === snapshot.updated_at &&
    completedTurn(snapshot.latest_turn) && proof.latest_turn_id === snapshot.latest_turn.id &&
    snapshot.latest_turn_id === snapshot.latest_turn.id;
}

function publicItem(item) {
  return {id: item.id, type: item.type, phase: item.phase, text: itemText(item)};
}

async function readTarget(tools, target, previous, {pageLimit = 32} = {}, observed = {}) {
  const args = {hostId: target.hostId, threadId: target.threadId, includeOutputs: false,
    itemLimit: 100, maxOutputCharsPerItem: 4000};
  const metadata = previous ? parse(await tools.mcp__codex_app__read_thread({...args, includeTurns: false})) : null;
  if (metadata && keyFor(metadata.thread) !== target.target_key) throw new Error("读取身份不匹配");
  const live = metadata?.thread;
  if (live) observeThread(observed, live);
  const trustedBody = live?.status?.type !== "notLoaded" || previous?.body_pagination_checked === true ||
    previous?.checkpoint?.pagination_checked === true;
  if (previous?.complete && trustedBody && !previous.checkpoint?.pending && validSourceVersion(live?.updatedAt) &&
      live.updatedAt === previous.updated_at) {
    const state = live.status?.type;
    let latestTurn = previous.latest_turn ?? null;
    let refreshedThread = live;
    if (state === "notLoaded") {
      const current = parse(await tools.mcp__codex_app__read_thread({...args,
        includeTurns: true, turnLimit: 1, itemLimit: 1, maxOutputCharsPerItem: 0}));
      if (keyFor(current.thread) !== target.target_key) throw new Error("末轮资格身份不匹配");
      observeThread(observed, current.thread);
      validateReadPagination(current);
      observeThread(observed, current.thread, latestTurnMetadata(current));
      if (current.thread.updatedAt !== live.updatedAt || current.thread.status?.type !== state)
        throw new Error("末轮资格读取期间状态或版本变化");
      latestTurn = latestTurnMetadata(current);
      refreshedThread = current.thread;
      if (latestTurn?.id !== previous.latest_turn_id) throw new Error("最新回合变化，需要补读公开上下文");
    }
    return {...previous, selected: true, status: ["active", "idle"].includes(state) ? state : "unknown",
      host_state: state, latest_turn: latestTurn,
      observed_updated_at: observed.updated_at ?? null, observed_latest_turn: observed.latest_turn ?? null,
      resume_eligibility: resumeEligibility(refreshedThread, latestTurn, true), result: "unchanged", reused: true};
  }
  const prior = trustedBody ? previous?.checkpoint?.anchor ?? null : null;
  const pending = previous?.checkpoint?.pending;
  let scan = trustedBody && pending && (pending.queue?.length || pending.turnCursor) && pending.stamp === live?.updatedAt ? JSON.parse(JSON.stringify(pending)) : null;
  let head, stamp, queue, turnCursor, entries;
  let requests = 0;
  let unversionedPages = scan?.unversionedPages === true;
  let thread = live;
  let latestTurn = scan?.latestTurn ?? null;
  if (scan) {
    ({head, stamp, queue, turnCursor, entries} = scan);
  } else {
    const data = parse(await tools.mcp__codex_app__read_thread({...args, includeTurns: true, turnLimit: previous ? 1 : 3}));
    requests++;
    if (keyFor(data.thread) !== target.target_key) throw new Error("读取身份不匹配");
    thread = data.thread;
    observeThread(observed, thread);
    validateReadPagination(data);
    observeThread(observed, thread, latestTurnMetadata(data));
    latestTurn = latestTurnMetadata(data);
    stamp = thread.updatedAt;
    queue = chronologicalTurns(data).reverse().map(t => ({id: t.id,
      items: (t.items ?? []).map(publicItem), nextItemCursor: t.nextItemCursor ?? null}));
    turnCursor = data.page?.nextCursor ?? null;
    entries = [];
    head = null;
  }
  let found = false;
  let complete = false;
  const seen = new Set();
  while (queue.length || (prior && turnCursor)) {
    if (!queue.length) {
      if (requests >= pageLimit) break;
      const token = `turn:${turnCursor}`;
      if (seen.has(token)) throw new Error("重复回合游标");
      seen.add(token);
      const data = parse(await tools.mcp__codex_app__read_thread({...args, cursor: turnCursor, turnLimit: 1}));
      requests++;
      if (keyFor(data.thread) !== target.target_key) throw new Error("补页身份不匹配");
      observeThread(observed, data.thread);
      validateReadPagination(data);
      if (data.thread.updatedAt !== stamp) throw new Error("补页期间来源版本变化");
      thread = data.thread;
      queue = chronologicalTurns(data).reverse().map(t => ({id: t.id,
        items: (t.items ?? []).map(publicItem), nextItemCursor: t.nextItemCursor ?? null}));
      turnCursor = data.page?.nextCursor ?? null;
      continue;
    }
    const current = queue[0];
    if (current.items !== null) {
      for (const item of [...current.items].reverse()) {
        if (!head && item.id) head = {turn: current.id, item: item.id};
        if (prior && prior.turn === current.id && prior.item === item.id) { found = true; break; }
        if (item.text?.trim()) entries.push({type: item.type === "userMessage" ? "user" :
          item.phase === "final_answer" ? "result" : "progress", turn_id: current.id,
          item_id: item.id, text: item.text});
      }
      current.items = null;
    }
    if (found) break;
    if (current.nextItemCursor) {
      if (requests >= pageLimit) break;
      const token = `item:${current.nextItemCursor}`;
      if (seen.has(token)) throw new Error("重复消息游标");
      seen.add(token);
      const data = parse(await tools.mcp__codex_app__read_thread({...args, itemCursor: current.nextItemCursor}));
      requests++;
      if (data.threadId !== target.threadId || data.turnId !== current.id) throw new Error("补页身份不匹配");
      if (data.thread && keyFor(data.thread) === target.target_key) observeThread(observed, data.thread);
      validateReadPagination(data);
      checkedCursor(data, "nextItemCursor");
      if (data.thread && (keyFor(data.thread) !== target.target_key || data.thread.updatedAt !== stamp))
        throw new Error("消息补页期间来源版本变化");
      if (data.thread) thread = data.thread;
      unversionedPages ||= !data.thread;
      current.items = (data.items ?? []).map(publicItem);
      current.nextItemCursor = data.nextItemCursor ?? null;
    } else queue.shift();
  }
  complete = Boolean(head) && (prior ? found : queue.length === 0);
  if (complete && unversionedPages) {
    const verified = parse(await tools.mcp__codex_app__read_thread({...args, includeTurns: false}));
    if (keyFor(verified.thread) === target.target_key) observeThread(observed, verified.thread);
    if (keyFor(verified.thread) !== target.target_key || verified.thread.updatedAt !== stamp)
      throw new Error("消息补页后来源版本变化，请重新读取");
    thread = verified.thread;
  }
  if (complete && scan && thread?.status?.type === "notLoaded") {
    const refreshed = parse(await tools.mcp__codex_app__read_thread({...args,
      includeTurns: true, turnLimit: 1, itemLimit: 1, maxOutputCharsPerItem: 0}));
    if (keyFor(refreshed.thread) !== target.target_key) throw new Error("续页末轮资格身份不匹配");
    observeThread(observed, refreshed.thread);
    validateReadPagination(refreshed);
    observeThread(observed, refreshed.thread, latestTurnMetadata(refreshed));
    if (refreshed.thread.updatedAt !== stamp) throw new Error("续页末轮资格来源版本变化");
    thread = refreshed.thread;
    latestTurn = latestTurnMetadata(refreshed);
    if (latestTurn?.id !== head?.turn) throw new Error("续页后最新回合变化，需要重新补读");
  }
  const state = thread?.status?.type;
  const chronological = entries.slice(0, 8).reverse();
  const lastUser = entries.find(x => x.type === "user") ?? previous?.last_user_msg ?? previous?.last_verified_evidence?.last_user_msg ?? null;
  const lastAssistant = entries.find(x => x.type !== "user") ?? previous?.last_assistant_msg ?? previous?.last_verified_evidence?.last_assistant_msg ?? null;
  const checkpoint = complete ? {anchor: head, pagination_checked: true} : {...(trustedBody ? previous?.checkpoint ?? {} : {}),
    pagination_checked: true,
    ...(queue.length || turnCursor ? {pending: {head, stamp, queue, turnCursor, entries, unversionedPages, latestTurn}} : {pending: null})};
  return {target_key: target.target_key, title: thread?.title, selected: true,
    status: ["active", "idle"].includes(state) ? state : "unknown", host_state: state,
    updated_at: complete ? stamp : previous?.updated_at ?? null, latest_turn_id: head?.turn ?? null, latest_item_id: head?.item ?? null,
    latest_turn: latestTurn, body_pagination_checked: true,
    resume_eligibility: resumeEligibility(thread, latestTurn, complete && head?.turn === latestTurn?.id),
    observed_updated_at: observed.updated_at ?? null, observed_latest_turn: observed.latest_turn ?? null,
    snippets: complete ? chronological : [], last_user_msg: complete ? lastUser : null,
    last_assistant_msg: complete ? lastAssistant : null,
    last_verified_evidence: !complete ? (previous?.complete ? {updated_at: previous.updated_at,
      last_user_msg: previous.last_user_msg, last_assistant_msg: previous.last_assistant_msg} : previous?.last_verified_evidence ?? null) : null,
    checkpoint, complete, result: complete ? "changed" : "gap", reused: false,
    reason: complete ? null : "尚未连续读到原断点，保留游标待续读"};
}

async function inspectTargets(tools, targets, options = {}) {
  if (!Array.isArray(targets) || targets.length < 1)
    throw new Error("显式读取目标数量无效");
  const unique = new Set();
  const normalized = targets.map((target) => {
    if (!HOST_ID.test(target?.hostId ?? "") || !ID.test(target?.threadId ?? ""))
      throw new Error("目标必须提供有效的 hostId 与 threadId");
    const target_key = `${target.hostId}:${target.threadId}`;
    if (unique.has(target_key)) throw new Error("读取目标重复");
    unique.add(target_key);
    return {...target, target_key};
  });
  const previous = new Map((options.previous?.conversations ?? []).map(row => [row.target_key, row]));
  const conversations = await mapParallel(normalized, async (target) => {
    let row;
    const observed = {};
    try {
      row = await readTarget(tools, target, previous.get(target.target_key), options, observed);
    } catch (error) {
      const prior = previous.get(target.target_key);
      row = {...prior, target_key: target.target_key, selected: true, status: "unknown", complete: false,
        host_state: observed.host_state ?? null, observed_updated_at: observed.updated_at ?? null,
        observed_latest_turn: observed.latest_turn ?? null,
        last_observed_host_state: prior?.host_state ?? null, latest_turn: null,
        latest_turn_id: null, latest_item_id: null, body_pagination_checked: false, resume_eligibility: null,
        snippets: [], last_user_msg: null, last_assistant_msg: null, reused: false, result: "gap",
        last_verified_evidence: prior?.complete ? {updated_at: prior.updated_at,
          last_user_msg: prior.last_user_msg, last_assistant_msg: prior.last_assistant_msg} : prior?.last_verified_evidence ?? null,
        reason: `读取失败：${String(error.message ?? error).slice(0, 220)}`};
    }
    if (options.onUpdate) {
      try { await options.onUpdate(row); } catch (error) { row.update_error = String(error.message ?? error); }
    }
    return row;
  }, options.concurrency ?? 6);
  return {schema: "dashboard-agent-context/v1", source: "explicit-targets",
    round_id: `explicit-${new Date().toISOString()}`, checked_at: new Date().toISOString(),
    selection_revision: 0, scope_revision: 0, selected_count: conversations.length,
    status_covered: conversations.filter((row) => row.status !== "unknown").length, conversations};
}

function validateBatch(context, batch, mode = "dry_run", {isolateTargetFailures = false} = {}) {
  if (!context || context.schema !== "dashboard-agent-context/v1" || !Array.isArray(context.conversations))
    throw new Error("缺少有效的 Dashboard 当轮 JSON 上下文");
  if (!batch || batch.schema !== "dashboard-agent-dispatch/v1" || batch.round_id !== context.round_id ||
      batch.selection_revision !== context.selection_revision)
    throw new Error("派发批次和读取轮次/勾选修订不匹配");
  if (!ID.test(batch.batch_id ?? "") || !Array.isArray(batch.assignments) ||
      batch.assignments.length < 1)
    throw new Error("派发批次 ID 或任务数量无效");
  if (!["dry_run", "send"].includes(mode)) throw new Error("派发模式必须是 dry_run 或 send");
  const available = new Map(context.conversations.filter((row) => row.selected === true)
    .map((row) => [row.target_key, row]));
  const targets = new Set();
  const stages = new Set();
  const assignments = batch.assignments.map((row) => {
    const parsedTarget = splitTargetKey(row.target_key);
    if (!parsedTarget || !available.has(row.target_key))
      throw new Error("目标必须来自本轮已勾选的 Codex 会话");
    if (targets.has(row.target_key)) throw new Error("每个目标一轮只发送一条合并后的任务消息");
    targets.add(row.target_key);
    if (!KEY.test(row.task_key ?? "") || !ID.test(row.stage_id ?? "") || !KEY.test(row.task_key + "/" + row.stage_id))
      throw new Error("任务键或阶段 ID 无效");
    const identity = `${row.target_key}/${row.task_key}/${row.stage_id}`;
    if (stages.has(identity)) throw new Error("批次内有重复的任务阶段");
    stages.add(identity);
    if (typeof row.prompt !== "string" || !row.prompt.trim() || row.prompt.length > MAX_PROMPT_CHARS)
      throw new Error("任务消息为空或超过长度上限");
    const snapshot = available.get(row.target_key);
    const resumeRequired = qualifiedResume(snapshot);
    const snapshotBlocked = !["active", "idle"].includes(snapshot.status) && !resumeRequired;
    if (snapshotBlocked && !isolateTargetFailures)
      throw new Error("未知或不可读状态的 Agent 不能进入派发批次");
    return {...row, marker: MARKER(row.task_key, row.stage_id), snapshot_status: snapshot.status,
      resume_required: resumeRequired,
      snapshot_blocked: snapshotBlocked,
      snapshot_incomplete: snapshot.complete === false || ["gap", "unknown", "deferred", "skipped"].includes(snapshot.result),
      hostId: parsedTarget.hostId, threadId: parsedTarget.threadId};
  });
  if (mode === "send") {
    const approval = batch.authorization;
    if (approval?.user_approved !== true || typeof approval.source_message_ref !== "string" ||
        approval.source_message_ref.trim().length < 8 || approval.source_message_ref.length > 240 ||
        typeof approval.quote !== "string" || approval.quote.trim().length < 8 ||
        !Array.isArray(approval.approved_targets) || assignments.some((row) => !approval.approved_targets.includes(row.target_key)))
      throw new Error("发送模式需要当前用户的明确授权、原消息定位和完整目标清单");
  }
  return assignments;
}

function liveDispatchGuard(data, row, inspected, idleOnly) {
  if (keyFor(data.thread) !== row.target_key) throw new Error("实时读取的会话身份不匹配");
  validateReadPagination(data);
  const state = data.thread.status?.type;
  const turn = latestTurnMetadata(data);
  const canResume = row.resume_required && resumeEligibility(data.thread, turn, true).eligible;
  if ((!["active", "idle"].includes(state) && !canResume) || (idleOnly && state !== "idle" && !canResume))
    return {status: "blocked", live_status: state, reason: "目标仍在运行或状态不可派发"};
  if (inspected?.updated_at != null && data.thread.updatedAt !== inspected.updated_at)
    return {status: "stale_context", live_status: state, reason: "目标有新消息，请补读后重新决策"};
  if (row.resume_required && (!completedTurn(turn) || turn.id !== inspected.latest_turn?.id ||
      !noActiveFlags(data.thread.status)))
    return {status: "stale_context", live_status: state, reason: "未加载接续的末轮或运行标志变化"};
  if ((data.turns ?? []).flatMap(t => t.items ?? []).some(item => itemText(item).includes(row.marker)))
    return {status: "duplicate", live_status: state, reason: "同任务阶段已送达"};
  return null;
}

async function dispatchBatch(tools, context, batch, options = {}) {
  const {mode = "dry_run", journal = null, onUpdate, idleOnly = false, confirm = true} = options;
  const assignments = validateBatch(context, batch, mode, {isolateTargetFailures: true});
  let pinnedNow;
  if (context.scope_source === "live-pinned") {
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
    pinnedNow = new Map([...currentCounts].map(([key, count]) => [key,
      count > 1 ? "duplicate-key" : duplicateMetadata.has(key) ? "duplicate-metadata" : roster.has(key) ? "verified" : "missing-metadata"]));
  }
  // Serialize shared journal transactions only; network I/O and independent projections keep moving.
  let journalTail = Promise.resolve();
  const journalCall = (method, items) => {
    const current = journalTail.then(() => journal[method](items));
    journalTail = current.catch(() => {});
    return current;
  };
  const outcomes = await mapParallel(assignments, async (row) => {
    const base = {target_key: row.target_key, task_key: row.task_key, stage_id: row.stage_id, marker: row.marker};
    let outcome;
    let claimed = false;
    const message = row.prompt + "\n\n---\n任务标记：" + row.marker;
    try {
      if (row.snapshot_blocked) throw new Error("未知或不可读状态的 Agent 不能进入派发批次");
      if (row.snapshot_incomplete) throw new Error("目标正文尚未连续补读完成");
      if (pinnedNow && !pinnedNow.has(row.target_key)) throw new Error("该对话已移出实时置顶范围");
      if (pinnedNow?.get(row.target_key) !== undefined && pinnedNow.get(row.target_key) !== "verified")
        throw new Error("该置顶目标的实时身份/元数据有缺项或重复");
      const data = parse(await tools.mcp__codex_app__read_thread({
        hostId: row.hostId, threadId: row.threadId, includeTurns: true, includeOutputs: false,
        turnLimit: 3, itemLimit: 100, maxOutputCharsPerItem: 1000,
      }));
      const state = data.thread.status?.type;
      const inspected = context.conversations.find(entry => entry.target_key === row.target_key);
      const guard = liveDispatchGuard(data, row, inspected, idleOnly);
      if (guard) {
        outcome = {...base, ...guard};
      } else if (mode === "dry_run") {
        outcome = {...base, status: "ready", live_status: state, message};
      } else {
        if (row.resume_required && !journal) throw new Error("未加载接续发送必须使用同一持久派发台账");
        if (journal) {
          const result = await journalCall("claim", [base]);
          claimed = result.items?.find(item => item.marker === row.marker)?.claimed === true;
          if (result.cleanup_error) base.cleanup_errors = [result.cleanup_error];
          if (!claimed) outcome = {...base, status: "duplicate", reason: "该任务阶段已有本机记录"};
        }
        if (!outcome) {
          let response;
          let sendAttempted = false;
          try {
            if (row.resume_required) {
              const fresh = parse(await tools.mcp__codex_app__read_thread({
                hostId: row.hostId, threadId: row.threadId, includeTurns: true, includeOutputs: false,
                turnLimit: 1, itemLimit: 100, maxOutputCharsPerItem: 1000,
              }));
              const changed = liveDispatchGuard(fresh, row, inspected, true);
              if (changed) outcome = {...base, ...changed, status: "needs_reconcile",
                pre_send_status: changed.status, send_attempted: false, send_not_attempted: true};
            }
            if (!outcome) {
              sendAttempted = true;
              response = await tools.mcp__codex_app__send_message_to_thread({
                hostId: row.hostId, threadId: row.threadId, prompt: message,
              });
              const detail = (response?.content ?? []).filter(x => x.type === "text").map(x => x.text).join(" ");
              outcome = {...base, live_status: state,
                status: response?.isError ? "needs_reconcile" : "accepted_by_tool", detail: detail.slice(0, 500)};
              if (!response?.isError) {
                outcome.delivery_status = "unconfirmed";
                try { outcome.receipt = parse(response); } catch {}
                if (confirm) {
                  try {
                    const after = parse(await tools.mcp__codex_app__read_thread({
                      hostId: row.hostId, threadId: row.threadId, includeOutputs: false,
                      turnLimit: 1, itemLimit: 100, maxOutputCharsPerItem: 1500,
                    }));
                    if (keyFor(after.thread) !== row.target_key) throw new Error("接手回读身份不匹配");
                    const turn = (after.turns ?? []).find(t => ID.test(outcome.receipt?.turnId ?? "") && t.id === outcome.receipt.turnId) ??
                      (after.turns ?? []).find(t => (t.items ?? []).some(item => itemText(item).includes(row.marker)));
                    if (turn) {
                      if (row.resume_required && turn.id === inspected.latest_turn?.id)
                        throw new Error("接手回读仍是发送前旧回合，未证实新阶段开工");
                      outcome.delivery_status = (turn.items ?? []).some(item => item.type === "agentMessage" ||
                        ["commandExecution", "mcpToolCall", "fileChange"].includes(item.type)) ? "started" : "delivered";
                      outcome.observed_turn_id = turn.id;
                      outcome.observed_turn_status = turn.status ?? null;
                    }
                  } catch (error) { outcome.readback_error = String(error.message ?? error); }
                }
              }
            }
          } catch (error) {
            outcome = {...base, status: "needs_reconcile", send_attempted: sendAttempted,
              send_not_attempted: !sendAttempted, detail: String(error.message ?? error).slice(0, 500)};
          }
          if (journal && claimed) {
            try {
              const finished = await journalCall("finish", [{marker: row.marker, status: outcome.status, detail: JSON.stringify(outcome)}]);
              if (finished?.cleanup_error) outcome.cleanup_errors = [...(outcome.cleanup_errors ?? []), finished.cleanup_error];
            }
            catch (error) { outcome.journal_error = String(error.message ?? error); outcome.status = "needs_reconcile"; }
          }
        }
      }
    } catch (error) {
      outcome = {...base, status: "blocked", reason: String(error.message ?? error),
        ...(error.cleanup_error ? {cleanup_errors: [error.cleanup_error]} : {})};
    }
    if (onUpdate) {
      try { await onUpdate(outcome); } catch (error) { outcome.update_error = String(error.message ?? error); }
    }
    return outcome;
  }, options.concurrency ?? 6);
  return {mode, round_id: context.round_id, batch_id: batch.batch_id, assignments: outcomes,
    retry_policy: "发送结果不明先回读原对话；不得自动重发"};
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

async function localJournal(tools, {
  repo, python,
  scriptDirectory = `${repo}/scripts`,
  stateDirectory = `${repo}/.tmp/agent-coordinator`,
}) {
  const store = `${stateDirectory}/dispatch.json`;
  const directory = stateDirectory;
  const quote = (value) => `'${value.replaceAll("'", "''")}'`;
  const created = await tools.exec_command({cmd: `New-Item -ItemType Directory -Force -Path ${quote(directory)} | Out-Null`,
    workdir: repo, max_output_tokens: 1000});
  if (created.exit_code !== 0) throw new Error(created.output);
  const journalCall = async (action, data) => {
    const request = `${directory}/request-${Date.now()}-${Math.random().toString(36).slice(2)}.json`;
    await tools.apply_patch(`*** Begin Patch\n*** Add File: ${request}\n+${JSON.stringify(data)}\n*** End Patch`);
    let result, primaryError;
    try {
      const response = await tools.exec_command({
        cmd: `& ${quote(python)} -B -X utf8 ${quote(`${scriptDirectory}/agent_dispatch_state.py`)} --store ${quote(store)} ${action} --input ${quote(request)}`,
        workdir: repo, max_output_tokens: 2000,
      });
      if (response.exit_code !== 0) throw new Error(response.output.trim());
      result = JSON.parse(response.output);
    } catch (error) { primaryError = error; }
    try {
      const cleanup = await tools.apply_patch(`*** Begin Patch\n*** Delete File: ${request}\n*** End Patch`);
      if (cleanup?.isError) throw new Error("request cleanup tool error");
    } catch (error) {
      const cleanup_error = {action, request, message: String(error.message ?? error)};
      if (primaryError) primaryError.cleanup_error = cleanup_error;
      else result.cleanup_error = cleanup_error;
    }
    if (primaryError) throw primaryError;
    return result;
  };
  return {
    claim: (items) => journalCall("claim", {items}),
    finish: (items) => journalCall("finish", {items}),
  };
}

async function dispatchExplicitCodeMode(tools, {
  repo, python,
  scriptDirectory = `${repo}/scripts`,
  stateDirectory = `${repo}/.tmp/agent-coordinator`,
  context, batch, mode = "dry_run", ...options
}) {
  if (context?.source !== "explicit-targets") throw new Error("缺少由 inspectTargets 生成的显式目标上下文");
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
