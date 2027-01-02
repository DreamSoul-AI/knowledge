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
  if (thread.paused === true || thread.manual_hold === true) observed.paused = true;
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
  if (live) {
    observeThread(observed, live);
    if (!validSourceVersion(live.updatedAt)) throw new Error("缺少有效来源版本");
  }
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
  let history = scan?.history ?? previous?.checkpoint?.history ?? null;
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
    if (!validSourceVersion(stamp)) throw new Error("缺少有效来源版本");
    queue = chronologicalTurns(data).reverse().map(t => ({id: t.id,
      items: (t.items ?? []).map(publicItem), nextItemCursor: t.nextItemCursor ?? null}));
    turnCursor = data.page?.nextCursor ?? null;
    // Initial reads cover only the requested recent turns. The older cursor is
    // evidence for a separate review, never an instruction to fetch all history.
    if (!prior) history = {complete: !turnCursor && data.page?.hasMore === false,
      older_cursor: turnCursor, source_version: stamp ?? null};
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
    ...(queue.length || turnCursor ? {pending: {head, stamp, queue, turnCursor, entries, unversionedPages, latestTurn, history}} : {pending: null})};
  checkpoint.history = history ?? {complete: false, older_cursor: null, source_version: null};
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
    if (typeof target?.hostId !== "string" || typeof target?.threadId !== "string" ||
        !HOST_ID.test(target.hostId) || !ID.test(target.threadId))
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
        latest_turn_id: null, latest_item_id: null, body_pagination_checked: false,
        resume_eligibility: observed.host_state && !validSourceVersion(observed.updated_at) ? {eligible: false} : null,
        snippets: [], last_user_msg: null, last_assistant_msg: null, reused: false, result: "gap",
        last_verified_evidence: prior?.complete ? {updated_at: prior.updated_at,
          last_user_msg: prior.last_user_msg, last_assistant_msg: prior.last_assistant_msg} : prior?.last_verified_evidence ?? null,
        reason: `读取失败：${String(error.message ?? error).slice(0, 220)}`};
    }
    // Preserve the legacy complete flag for requested-window and checkpoint consumers.
    row.window_complete = row.complete === true;
    row.history_complete = row.window_complete && row.checkpoint?.history?.complete === true;
    if (observed.paused || target.paused === true || target.manual_hold === true ||
        options.pausedKeys?.includes(target.target_key)) row.paused = true;
    if (options.onUpdate) {
      try { await options.onUpdate(row); } catch (error) { row.update_error = String(error.message ?? error); }
    }
    return row;
  }, options.concurrency ?? 6);
  return {schema: "dashboard-agent-context/v1", source: "explicit-targets",
    window_complete: conversations.every(row => row.window_complete),
    history_complete: conversations.every(row => row.history_complete),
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
    const held = snapshot.paused === true || snapshot.manual_hold === true;
    const snapshotBlocked = held ||
      (!["active", "idle"].includes(snapshot.status) && !resumeRequired);
    if (snapshotBlocked && !isolateTargetFailures)
      throw new Error("未知或不可读状态的 Agent 不能进入派发批次");
    return {...row, marker: MARKER(row.task_key, row.stage_id), snapshot_status: snapshot.status,
      resume_required: resumeRequired,
      snapshot_blocked: snapshotBlocked, held,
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
  if (data.thread.paused === true || data.thread.manual_hold === true)
    return {status: "blocked", reason: "已暂停，不能派发"};
  const state = data.thread.status?.type;
  const turn = latestTurnMetadata(data);
  const canResume = row.resume_required && resumeEligibility(data.thread, turn, true).eligible;
  if ((!["active", "idle"].includes(state) && !canResume) || (idleOnly && state !== "idle" && !canResume))
    return {status: "blocked", live_status: state, reason: "目标仍在运行或状态不可派发"};
  if (!validSourceVersion(inspected?.updated_at) || !validSourceVersion(data.thread.updatedAt))
    return {status: "blocked", live_status: state, reason: "缺少有效的快照或实时来源版本"};
  if (data.thread.updatedAt !== inspected.updated_at)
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
    if (typeof options.checkPinned !== "function") throw new Error("置顶范围必须经巡检入口实时复核");
    pinnedNow = await options.checkPinned(tools);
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
      if (row.held) throw new Error("已暂停，不能派发");
      if (row.resume_required && options.allowQualifiedResume !== true)
        throw new Error("未加载接续需由原巡检策略核准");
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
        if (!journal?.claim || !journal?.finish) throw new Error("发送必须使用同一持久派发台账");
        if (journal) {
          const result = await journalCall("claim", [base]);
          claimed = result.items?.find(item => item.marker === row.marker)?.claimed === true;
          if (result.cleanup_error) base.cleanup_errors = [result.cleanup_error];
          if (!claimed) {
            const prior = result.items?.find(item => item.marker === row.marker);
            const pending = ["pending", "needs_reconcile"].includes(prior?.status);
            outcome = {...base, status: pending ? "needs_reconcile" : "duplicate",
              reason: "该任务阶段已有本机记录，先回读，不重发"};
          }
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

async function localJournal(tools, {
  repo, python,
  scriptDirectory, stateDirectory,
}) {
  if (![repo, python, scriptDirectory, stateDirectory].every(value => typeof value === "string" && value.trim()))
    throw new Error("请指定工作目录、解释器、已核脚本目录和原持久派发台账目录");
  const store = `${stateDirectory}/dispatch.json`;
  const directory = stateDirectory;
  const quote = (value) => `'${value.replaceAll("'", "''")}'`;
  if (stateDirectory.split(/[\\/]/).some(part => part.toLowerCase() === ".workspace"))
    throw new Error("不可使用已退役台账目录");
  const existing = await tools.exec_command({cmd: "Test-Path -LiteralPath " + quote(store) + " -PathType Leaf",
    workdir: repo, max_output_tokens: 1000});
  if (existing.exit_code !== 0 || existing.output.trim().toLowerCase() !== "true")
    throw new Error("缺少原持久派发台账，请先核实原位置，首次使用须单独获准初始化");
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
  scriptDirectory, stateDirectory,
  context, batch, mode = "dry_run", ...options
}) {
  if (context?.source !== "explicit-targets") throw new Error("缺少由 inspectTargets 生成的显式目标上下文");
  validateBatch(context, batch, mode, {isolateTargetFailures: true});
  return dispatchBatch(tools, context, batch, {mode, ...options,
    journal: mode === "send" ? await localJournal(tools, {repo, python, scriptDirectory, stateDirectory}) : null});
}

module.exports = {inspectTargets, validateBatch, dispatchBatch, localJournal, dispatchExplicitCodeMode,
  helpers: {splitTargetKey, parse, keyFor}};
