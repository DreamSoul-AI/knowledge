/* Run through Code Mode with the desktop's native, read-only thread tools. */
"use strict";

const ID = /^[a-zA-Z0-9_-]{1,128}$/;
const HOST_ID = /^[A-Za-z0-9_.-]+(?::[A-Za-z0-9_.-]+)*$/;
const LANE_COUNT = 6;
const PAGES_PER_THREAD = 3;
const ITEM_LIMIT = 32;
const ROUND_READ_MS = 40_000;
const HISTORY_REQUEST_MS = 5_000;

class ReadLimit extends Error {
  constructor(reason, inFlight = false) {
    super(reason === "deadline" ? "正文读取达到本轮时限" : "该会话的正文查询超时");
    this.reason = reason;
    this.inFlight = inFlight;
  }
}

async function timeBound(read, timeout, error) {
  let timer;
  try {
    return await Promise.race([read(), new Promise((_, reject) => {
      timer = setTimeout(() => reject(error), timeout);
    })]);
  } finally {
    clearTimeout(timer);
  }
}

function parse(result) {
  if (result.isError) throw new Error("Native read failed");
  return JSON.parse(result.content.find((item) => item.type === "text").text);
}

function keyFor(row) {
  return row.kind === "codex" && HOST_ID.test(row.hostId ?? "") && ID.test(row.id ?? "") ? `${row.hostId}:${row.id}` : null;
}

function splitTargetKey(key) {
  if (typeof key !== "string") return null;
  const separator = key.lastIndexOf(":");
  if (separator < 1) return null;
  const hostId = key.slice(0, separator), threadId = key.slice(separator + 1);
  return HOST_ID.test(hostId) && ID.test(threadId) ? {hostId, threadId} : null;
}

function sidebar(payload) {
  if (!Array.isArray(payload.sections) || payload.unavailableHosts?.includes("local"))
    throw new Error("Local sidebar unavailable");
  const pinned = payload.sections.find((section) => section.sectionId === "pinned");
  if (!pinned || !Array.isArray(payload.pinnedThreads)) throw new Error("Pinned roster unavailable");
  const sections = payload.sections.map((section) => {
    const keys = section.itemKeys.filter((key) => typeof key === "string" && key.startsWith("codex:thread:"))
      .map((key) => key.slice("codex:thread:".length)).filter((key) => splitTargetKey(key));
    return {id: section.sectionId, name: section.name, keys, other_count: section.itemKeys.length - keys.length};
  });
  const confirmed = new Set(payload.pinnedThreads.map(keyFor).filter(Boolean));
  const pinnedKeys = sections.find((section) => section.id === "pinned").keys;
  if (confirmed.size !== pinnedKeys.length || pinnedKeys.some((key) => !confirmed.has(key)))
    throw new Error("Pinned roster is incomplete");
  const threads = Object.fromEntries([...payload.threads, ...payload.pinnedThreads]
    .flatMap((row) => keyFor(row) ? [[keyFor(row), {title: row.title}]] : []));
  return {sampled_at: new Date().toISOString(), sections, threads};
}

function nativeIdentity(key) {
  const identity = splitTargetKey(key);
  if (!identity) throw new Error("Malformed target identity");
  return identity;
}

function statusOf(value) {
  return ["active", "idle"].includes(value) ? value : "unknown";
}

async function parallel(rows, work, lanes = LANE_COUNT) {
  let cursor = 0;
  const output = new Array(rows.length);
  await Promise.all(Array.from({length: Math.min(rows.length, lanes)}, async () => {
    while (cursor < rows.length) {
      const index = cursor++;
      output[index] = await work(rows[index]);
    }
  }));
  return output;
}

function visible(item, turnId) {
  let type, message;
  if (item.type === "userMessage") {
    type = "user";
    message = item.content?.filter((entry) => entry.type === "text").map((entry) => entry.text).join(" ");
    if (/^\s*<(codex_delegation|environment_context|INSTRUCTIONS|send_user_message_question_reply)\b/i.test(message ?? "")) return null;
  } else if (item.type === "agentMessage" && ["final_answer", "commentary"].includes(item.phase)) {
    type = item.phase === "final_answer" ? "result" : "progress";
    message = item.text;
  }
  if (typeof message !== "string" || !message.trim() || !ID.test(item.id ?? "")) return null;
  const links = [...message.matchAll(/\]\((?:<([^>\n]+)>|([^\s)]+))\)/g)]
    .map((match) => match[1] || match[2])
    .filter((url) => /^(https?:\/\/|codex:\/\/threads\/|[A-Za-z]:[/\\])/.test(url) && url.length <= 240)
    .slice(0, 3);
  return {type, turn_id: turnId, item_id: item.id, text: message.replace(/\s+/g, " ").slice(0, 650), links};
}

async function changes(row, metadata, read, pageLimit = PAGES_PER_THREAD) {
  const baseline = row.checkpoint ?? {};
  const prior = baseline.anchor ?? null;
  // Older partial records contain cursors but no evidence. Re-read from the newest page against the old anchor.
  const pending = baseline.pending?.snippets && baseline.pending.stamp === metadata.updatedAt ? baseline.pending : null;
  const fresh = pending ?? {stamp: metadata.updatedAt, head: null, turnCursor: null, itemCursor: null, new_items: 0};
  const excerpts = {...fresh.snippets};
  const scan = {...fresh, snippets: excerpts};
  const useful = (result, reason, checkpoint, complete = false) => ({result, reason, checkpoint, complete, prior,
    cursor: checkpoint?.pending?.itemCursor ?? checkpoint?.pending?.turnCursor ?? checkpoint?.anchor ?? prior,
    snippets: complete ? Object.values(excerpts) : []});
  const resumable = () => scan.itemCursor || scan.turnCursor ? {...baseline, pending: scan} : baseline;
  for (let page = 0; page < pageLimit; page++) {
    const itemPage = Boolean(scan.itemCursor);
    const cursor = itemPage ? {itemCursor: scan.itemCursor} : scan.turnCursor ? {cursor: scan.turnCursor} : {};
    let packet;
    try {
      packet = await read({...nativeIdentity(row.key), ...cursor, turnLimit: 1, itemLimit: ITEM_LIMIT,
        includeOutputs: false, maxOutputCharsPerItem: 800});
    } catch (error) {
      if (error instanceof ReadLimit) {
        return {...useful(error.reason === "deadline" ? "deferred" : "unknown", error.message, resumable()),
          abandoned_request: error.inFlight};
      }
      return useful("unknown", "正文读取失败", resumable());
    }
    if (!packet || typeof packet !== "object")
      return useful("unknown", "宿主没有返回正文页", resumable());
    if (packet.thread && packet.thread.updatedAt !== scan.stamp)
      return useful("unknown", "正文读取期间来源版本变化，请重读", {...baseline, pending: null});
    scan.unversionedPages ||= itemPage && !packet.thread;
    let turn;
    if (itemPage) {
      if (packet.threadId !== nativeIdentity(row.key).threadId || (scan.itemTurn && scan.itemTurn !== packet.turnId))
        return useful("unknown", "补页的会话或回合身份不一致", resumable());
      turn = {id: packet.turnId, items: packet.items, nextItemCursor: packet.nextItemCursor};
    } else {
      if (!packet.thread || keyFor(packet.thread) !== row.key || statusOf(packet.thread.status?.type) === "unknown")
        return useful("unknown", "读取期间宿主状态变为未知", resumable());
      turn = packet.turns?.[0];
    }
    if (!turn || !ID.test(turn.id) || !Array.isArray(turn.items))
      return useful("unknown", "未取得完整的回合或消息页", resumable());
    if (!itemPage) scan.turnCursor = packet.page?.nextCursor ?? null;
    scan.itemCursor = turn.nextItemCursor ?? null;
    scan.itemTurn = scan.itemCursor ? turn.id : null;
    const items = turn.items.filter((item) => ID.test(item?.id ?? ""));
    if (!scan.head && items.length) scan.head = {turn: turn.id, item: items[items.length - 1].id};
    let found = false;
    for (const item of [...items].reverse()) {
      if (prior?.turn === turn.id && prior.item === item.id) {
        found = true;
        break;
      }
      scan.new_items++;
      const snippet = visible(item, turn.id);
      if (snippet && !excerpts[snippet.type]) excerpts[snippet.type] = snippet;
    }
    if (found || (!scan.itemCursor && (!prior || (prior.turn === turn.id && !prior.item)))) {
      if (!scan.head) return useful("unknown", "没有可定位的消息", resumable());
      if (scan.unversionedPages) {
        try {
          const verified = await read({...nativeIdentity(row.key), includeTurns: false});
          if (keyFor(verified?.thread ?? {}) !== row.key || verified.thread.updatedAt !== scan.stamp)
            return useful("unknown", "消息补页后来源版本变化，请重读", {...baseline, pending: null});
        } catch (error) {
          return {...useful(error instanceof ReadLimit && error.reason === "deadline" ? "deferred" : "unknown",
            "消息补页后版本核验失败，请重读", {...baseline, pending: null}), abandoned_request: error.inFlight};
        }
      }
      if (Object.keys(excerpts).length)
        return useful("changed", "已补读至原断点", {stamp: scan.stamp, anchor: scan.head}, true);
      if (found && !scan.new_items)
        return useful("unchanged", "已确认无新增消息", {stamp: scan.stamp, anchor: scan.head}, true);
      return useful("unknown", "没有取得新增公开指令或成果，保留旧断点", baseline);
    }
    if (!scan.turnCursor && !scan.itemCursor)
      return useful("unknown", "分页未找到原断点，保留旧断点", baseline);
  }
  return useful("deferred", "已读取一批，尚待接上旧断点", {...baseline, pending: scan});
}

function pendingCursor(checkpoint) {
  const pending = checkpoint?.pending;
  if (!pending) return null;
  if (pending.itemCursor) return `item:${pending.itemCursor}`;
  return pending.turnCursor ? `turn:${pending.turnCursor}` : null;
}

async function collectHistory(checks, read, deadline, metrics, {concurrency = LANE_COUNT, onUpdate} = {}) {
  const queue = [];
  const output = checks.map(({row, hostState, flags, status, updatedAt}, index) => {
    const prior = row.checkpoint?.anchor ?? null;
    const base = {key: row.key, title: row.title, status, host_state: hostState, updated_at: updatedAt, flags, prior, cursor: prior};
    if (status === "unknown" || !Number.isFinite(updatedAt))
      return {...base, result: "unknown", reason: hostState === "notLoaded" ? "宿主未加载"
        : hostState === "read_error" ? "宿主状态读取失败" : "缺少可核状态或来源时间"};
    if (!row.checkpoint?.pending && updatedAt === row.checkpoint?.stamp)
      return {...base, complete: true, result: "unchanged"};
    const priorCursor = row.checkpoint?.pending?.snippets && row.checkpoint.pending.stamp === updatedAt ? pendingCursor(row.checkpoint) : null;
    queue.push({index, base, row, updatedAt, pages: 1, seen: new Set([priorCursor])});
    return null;
  });
  metrics.history_candidates = queue.length;
  metrics.same_round_continued = 0;
  let next = 0;
  const publish = async row => {
    if (!onUpdate) return;
    try { await onUpdate(row); } catch (error) { row.update_error = String(error.message ?? error); }
  };
  const initialUpdates = output.filter(Boolean).map(publish);
  await Promise.all(Array.from({length: Math.min(queue.length, concurrency)}, async () => {
    while (next < queue.length && Date.now() < deadline) {
      const entry = queue[next++];
      const {index, base, row, updatedAt, pages, seen} = entry;
      const {abandoned_request: abandoned, ...result} = await changes(row, {updatedAt}, read, pages);
      output[index] = {...base, ...result};
      await publish(output[index]);
      if (abandoned) break; // Leave this lane idle for the round while the uncancellable host call is outstanding.
      const cursor = pendingCursor(result.checkpoint);
      if (result.result !== "deferred" || !cursor) continue;
      if (Date.now() >= deadline) {
        output[index].reason = "正文读取达到本轮时限";
        continue;
      }
      if (seen.has(cursor)) {
        output[index] = {...output[index], result: "unknown", reason: "宿主重复返回补页游标"};
        await publish(output[index]);
        continue;
      }
      if (pages === 1) metrics.same_round_continued++;
      seen.add(cursor);
      queue.push({...entry, row: {...row, checkpoint: result.checkpoint}, pages: PAGES_PER_THREAD});
    }
  }));
  for (let i = next; i < queue.length; i++) {
    const {index, base} = queue[i];
    const reason = Date.now() >= deadline ? "正文读取达到本轮时限" : "正文读取车道因宿主超时暂不可用";
    output[index] = {...(output[index] ?? {...base, result: "deferred", complete: false, snippets: []}), reason};
  }
  await Promise.all(initialUpdates);
  return output;
}

function firstHistoryOverlap(trace) {
  const history = trace.filter((call) => call.group === "history_requests")
    .sort((left, right) => left.start_ms - right.start_ms);
  for (let i = 0; i < history.length; i++) {
    const left = history[i];
    for (let j = i + 1; j < history.length && history[j].start_ms < left.end_ms; j++) {
      const right = history[j];
      if (left.key !== right.key && right.start_ms < right.end_ms) return [[left, right]];
    }
  }
  return [];
}

async function runPatrol({native, local, rosterOnly = false, readBudgetMs = ROUND_READ_MS, requestTimeoutMs = HISTORY_REQUEST_MS,
  concurrency = LANE_COUNT, reuseSidebarStatus = false, onUpdate}) {
  if (!Number.isInteger(concurrency) || concurrency < 1 || concurrency > 32) throw new Error("并发数必须在1至32之间");
  const started = Date.now();
  const deadline = started + readBudgetMs;
  const trace = [];
  const metrics = {outer_calls: 1, sidebar_requests: 0, status_requests: 0, history_requests: 0, history_timeouts: 0};
  const lookup = async (args, group) => {
    const isHistory = group === "history_requests";
    const remaining = deadline - Date.now();
    if (isHistory && remaining <= 0) throw new ReadLimit("deadline");
    metrics[group]++;
    const requestStarted = Date.now() - started;
    let result;
    try {
      const response = isHistory ? await timeBound(() => native.read(args), Math.min(remaining, requestTimeoutMs),
        new ReadLimit(remaining <= requestTimeoutMs ? "deadline" : "timeout", true)) : await native.read(args);
      return parse(response);
    } catch (error) {
      if (error instanceof ReadLimit) {
        metrics.history_timeouts++;
        result = error.reason;
      }
      throw error;
    } finally {
      trace.push({key: `${args.hostId}:${args.threadId}`, group, start_ms: requestStarted, end_ms: Date.now() - started, result});
    }
  };
  metrics.sidebar_requests++;
  const payload = parse(await native.list({mode: "recent", limit: 50}));
  const census = sidebar(payload);
  const start = await local("census", census);
  metrics.sidebar_and_store_ms = Date.now() - started;
  if (rosterOnly) return {mode: "roster", revision: start.revision, sections: start.sections,
    pinned: census.sections.find((section) => section.id === "pinned").keys.length, metrics};

  const statusStarted = Date.now();
  const rosterMetadata = new Map([...payload.threads, ...payload.pinnedThreads].filter(keyFor).map(row => [keyFor(row), row]));
  const checks = await parallel(start.selected, async (row) => {
    try {
      const cached = rosterMetadata.get(row.key);
      const result = reuseSidebarStatus && cached && Number.isFinite(cached.updatedAt)
        ? {thread: {...cached, status: typeof cached.status === "string" ? {type: cached.status} : cached.status}}
        : await lookup({...nativeIdentity(row.key), includeTurns: false}, "status_requests");
      if (keyFor(result.thread) !== row.key) throw new Error("Source identity mismatch");
      const hostState = result.thread.status?.type ?? "missing";
      const flags = (result.thread.status?.activeFlags ?? []).filter((flag) => ID.test(flag)).slice(0, 6);
      return {row, hostState, flags, status: statusOf(hostState), updatedAt: result.thread.updatedAt};
    } catch {
      return {row, hostState: "read_error", status: "unknown"};
    }
  }, concurrency);
  metrics.status_ms = Date.now() - statusStarted;
  const recheck = await local("read");
  if (recheck.revision !== start.revision) return {result: "scope_changed", retry: true, metrics};
  const detailStarted = Date.now();
  const collected = await collectHistory(checks, (args) => lookup(args, "history_requests"), deadline, metrics, {concurrency, onUpdate});
  metrics.history_ms = Date.now() - detailStarted;
  metrics.history_overlaps = firstHistoryOverlap(trace);
  const checkpoints = Object.fromEntries(collected.filter((row) => row.checkpoint).map((row) => [row.key, row.checkpoint]));
  const byKey = new Map(collected.map(({checkpoint, ...row}) => [row.key, row]));
  const currentRoster = new Map([...payload.threads, ...payload.pinnedThreads]
    .filter(keyFor).map((row) => [keyFor(row), row.status?.type ?? row.status]));
  const rows = Object.entries(start.choices).map(([key, choice]) => {
    const hostState = currentRoster.get(key);
    return {key, title: choice.title || choice.chat_id, selected: choice.selected, policy: choice.policy,
      ...(byKey.get(key) ?? {status: statusOf(hostState), host_state: hostState, result: "skipped"})};
  });
  metrics.native_requests = metrics.sidebar_requests + metrics.status_requests + metrics.history_requests;
  metrics.context_chars = JSON.stringify(Object.groupBy(rows, (row) => row.result)).length;
  const checked_at = new Date().toISOString();
  const round_id = `${checked_at}/${start.revision}`;
  const saved = await local("finish", {revision: start.revision, checked_at, round_id, checkpoints,
    rows: Object.fromEntries(collected.map(({key, status, result, reason, complete, snippets}) => [
      key, {status, result, reason, complete, evidence_refs: snippets?.map(({type, turn_id, item_id}) => ({type, turn_id, item_id}))},
    ])),
    report_rows: rows.filter((row) => row.selected), metrics});
  const rejected = new Set(saved.checkpoint_rejections ?? []);
  const groups = Object.groupBy(rows.map((row) => rejected.has(row.key)
    ? {...row, result: "unknown", reason: "新断点未通过持久化校验", complete: false, cursor: row.prior, snippets: []}
    : row), (row) => row.result);
  metrics.total_ms = Date.now() - started;
  return {round_id, checked_at, selection_revision: start.selection_revision, report: saved.report,
    scope_revision: saved.revision, sections: start.sections, trace,
    selected: checks.length, status_covered: checks.filter((item) => item.status !== "unknown").length,
    groups, metrics};
}

async function runCodeMode(tools, {repo, scope, ledger, python, rosterOnly = false, receipt, ...options}) {
  const quote = (value) => `'${value.replaceAll("'", "''")}'`;
  const local = async (action, data) => {
    const path = `${scope.slice(0, scope.lastIndexOf("/"))}/transport-${Date.now()}-${Math.random().toString(36).slice(2)}.json`;
    if (data) await tools.apply_patch(`*** Begin Patch\n*** Add File: ${path}\n+${JSON.stringify(data)}\n*** End Patch`);
    try {
      const command = `& ${quote(python)} -B -X utf8 scripts/patrol_scope.py --scope ${quote(scope)} ${action}`
        + (data ? ` --input ${quote(path)} --ledger ${quote(ledger)}` : "");
      const response = await tools.exec_command({cmd: command, workdir: repo, max_output_tokens: action === "deliver" ? 65000 : 28000});
      if (response.exit_code !== 0) throw new Error(response.output.trim());
      return JSON.parse(response.output);
    } finally {
      if (data) await tools.apply_patch(`*** Begin Patch\n*** Delete File: ${path}\n*** End Patch`);
    }
  };
  if (receipt) return local("verify", receipt);
  const result = await runPatrol({native: {list: tools.mcp__codex_app__list_threads, read: tools.mcp__codex_app__read_thread},
    local, rosterOnly, ...options});
  if (rosterOnly || result.result === "scope_changed") return result;
  if (!result.report || result.round_id !== result.report.round_id ||
      result.report.selection_revision !== result.selection_revision || result.report.scope_revision !== result.scope_revision)
    throw new Error("没有匹配当轮勾选的巡检 Markdown，请先补采");
  const delivered = await local("deliver", result.report);
  return {...delivered, context: coordinatorContext(result, delivered.receipt)};
}

function coordinatorContext(result, receipt) {
  const conversations = Object.values(result.groups).flat().map((row) => ({
    target_key: row.key,
    title: row.title,
    selected: row.selected !== false && row.result !== "skipped",
    updated_at: row.updated_at,
    status: row.status,
    host_state: row.host_state,
    result: row.result,
    complete: row.complete === true,
    reason: row.reason ?? null,
    prior: row.prior ?? null,
    cursor: row.cursor ?? null,
    snippets: (row.snippets ?? []).map(({type, turn_id, item_id, text, links}) =>
      ({type, turn_id, item_id, text, links})),
  }));
  return {
    schema: "dashboard-agent-context/v1",
    round_id: result.round_id,
    checked_at: result.checked_at,
    selection_revision: result.selection_revision,
    scope_revision: result.scope_revision,
    selected_count: result.selected,
    status_covered: result.status_covered,
    conversations,
    receipt,
  };
}

module.exports = {runPatrol, runCodeMode, changes, coordinatorContext};
