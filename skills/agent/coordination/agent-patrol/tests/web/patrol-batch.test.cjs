const test = require('node:test');
const assert = require('node:assert/strict');
const {runPatrol, changes, coordinatorContext} = require('../../scripts/patrol_batch.js');

const reply = (payload) => ({content: [{type: 'text', text: JSON.stringify(payload)}]});
const host = (id, status = 'idle', updatedAt = 2) => ({id, kind: 'codex', hostId: 'local', status: {type: status}, updatedAt});

test('coordinator context is a bounded JSON projection of the current selected batch', () => {
  const result = {round_id: 'round-1', checked_at: '2026-12-18T03:00:00Z', selection_revision: 3,
    scope_revision: 8, selected: 1, status_covered: 1, groups: {changed: [{
      key: 'local:agent-a', title: 'Agent A', status: 'idle', host_state: 'idle', result: 'changed',
      complete: true, reason: null, prior: {turn: 'old', item: 'old-item'}, cursor: {turn: 'new', item: 'result'},
      snippets: [{type: 'result', turn_id: 'new', item_id: 'result', text: '已完成', links: ['D:/result.md']}],
    }], unknown: []}};
  const receipt = {round_id: 'round-1', sha256: 'digest', read_at: 'now'};
  const context = coordinatorContext(result, receipt);
  assert.equal(context.schema, 'dashboard-agent-context/v1');
  assert.equal(context.conversations.length, 1);
  assert.equal(context.conversations[0].target_key, 'local:agent-a');
  assert.equal(context.conversations[0].selected, true);
  assert.equal(context.conversations[0].snippets[0].item_id, 'result');
  assert.equal(context.receipt, receipt);
});

test('complete roster, selected metadata, changed history and opt-out share one batch', async () => {
  const ids = ['stable', 'changed', 'unloaded', 'unselected'];
  const pinnedThreads = ids.map((id) => host(id));
  const selected = [
    {key: 'local:stable', checkpoint: {stamp: 2, anchor: {turn: 'stable-turn', item: 'stable-item'}}},
    {key: 'local:changed', checkpoint: {anchor: {turn: 'latest', item: 'old-item'}, stamp: 1}},
    {key: 'local:unloaded', checkpoint: {anchor: {turn: 'hold', item: 'last'}}},
  ];
  const snapshot = {revision: 11, sections: [{id: 'pinned'}], selected,
    choices: Object.fromEntries(ids.map((chat_id) => [`local:${chat_id}`,
      {chat_id, selected: chat_id !== 'unselected', policy: chat_id === 'unselected' ? 'candidate' : 'registered'}]))};
  const calls = [];
  let overlaps = 0;
  let inFlight = 0;
  let finished;
  const result = await runPatrol({
    native: {
      async list() {
        return reply({sections: [{sectionId: 'pinned', name: 'Pinned',
          itemKeys: ids.map((id) => `codex:thread:local:${id}`)}], pinnedThreads, threads: []});
      },
      async read(args) {
        calls.push(args);
        inFlight++;
        overlaps = Math.max(overlaps, inFlight);
        await new Promise(setImmediate);
        inFlight--;
        const thread = host(args.threadId, args.threadId === 'unloaded' ? 'notLoaded' : 'idle');
        if (args.includeTurns === false) return reply({thread});
        assert.equal(args.threadId, 'changed');
        const items = args.itemCursor ? [{id: 'old-item', type: 'reasoning'}] : [
          {id: 'user', type: 'userMessage', content: [{type: 'text', text: '先验收本机输出'}]},
          {id: 'tool', type: 'commandExecution', output: 'excluded'},
          {id: 'final', type: 'agentMessage', phase: 'final_answer', text: '通过 [证据](D:/result.md)'},
        ];
        if (args.itemCursor) return reply({threadId: 'changed', turnId: 'latest', items, nextItemCursor: null});
        return reply({thread, page: {}, turns: [{id: 'latest', items, nextItemCursor: 'more'}]});
      },
    },
    async local(action, data) {
      if (action === 'finish') {
        finished = data;
        return {revision: 12};
      }
      if (action === 'census') assert.equal(data.sections[0].keys.length, 4);
      return snapshot;
    },
  });
  assert.equal(result.metrics.status_requests, 3);
  assert.equal(result.metrics.history_requests, 3); // Two body pages plus the unversioned-item-page verification.
  assert.ok(overlaps >= 2);
  assert.ok(!calls.some(({threadId}) => threadId === 'unselected'));
  assert.equal(result.groups.unchanged[0].cursor.item, 'stable-item');
  assert.equal(result.groups.unknown[0].host_state, 'notLoaded');
  assert.deepEqual(finished.checkpoints['local:changed'].anchor, {turn: 'latest', item: 'final'});
  assert.equal(finished.rows['local:changed'].complete, true);
  assert.deepEqual(result.groups.changed[0].snippets.map((entry) => entry.item_id), ['final', 'user']);
  assert.deepEqual(result.groups.changed[0].snippets[0].links, ['D:/result.md']);
});

test('a delayed native page retains the most recent user and result across rounds', async () => {
  const old = {anchor: {turn: 'turn', item: 'old'}, stamp: 1};
  let pages = 0;
  const read = async (args) => {
    if (args.includeTurns === false) return {thread: host("work")};
    pages++;
    if (pages === 4) assert.equal(args.itemCursor, 'page-3');
    const nextItemCursor = pages < 4 ? `page-${pages}` : null;
    const items = [
      ...(pages === 4 ? [{id: 'old', type: 'reasoning'}] : []),
      {id: `user-${pages}`, type: 'userMessage', content: [{type: 'text', text: `第 ${pages} 页要求`}]},
      {id: `result-${pages}`, type: 'agentMessage', phase: 'final_answer', text: '已交付 [证据](D:/result.md)'},
    ];
    if (args.itemCursor) return {threadId: 'work', turnId: 'turn', items, nextItemCursor};
    return {thread: host('work'), page: {}, turns: [{id: 'turn', nextItemCursor, items}]};
  };
  const first = await changes({key: 'local:work', checkpoint: old}, {updatedAt: 2}, read);
  assert.equal(first.result, 'deferred');
  assert.deepEqual(first.snippets, []);
  assert.deepEqual(first.checkpoint.anchor, old.anchor);
  assert.equal(first.checkpoint.pending.itemCursor, 'page-3');
  const checkpoint = JSON.parse(JSON.stringify(first.checkpoint));
  const failed = await changes({key: 'local:work', checkpoint}, {updatedAt: 2}, async () => {
    throw new Error('host early return');
  });
  assert.equal(failed.result, 'unknown');
  assert.equal(failed.complete, false);
  assert.deepEqual(failed.snippets, []);
  assert.deepEqual(failed.checkpoint, checkpoint);
  const second = await changes({key: 'local:work', checkpoint: failed.checkpoint}, {updatedAt: 2}, read);
  assert.equal(second.result, 'changed');
  assert.equal(second.complete, true);
  assert.deepEqual(second.checkpoint.anchor, {turn: 'turn', item: 'result-1'});
  assert.equal(second.checkpoint.pending, undefined);
  assert.deepEqual(Object.fromEntries(second.snippets.map((item) => [item.type, item.item_id])),
    {result: 'result-1', user: 'user-1'});
  assert.deepEqual(second.snippets[0].links, ['D:/result.md']);
});

test('a legacy cursor with no carried excerpts starts again from the trusted anchor', async () => {
  const checkpoint = {anchor: {turn: 'turn', item: 'old'}, stamp: 1,
    pending: {stamp: 2, itemCursor: 'legacy-cursor', saw_public: true, head: {turn: 'turn', item: 'lost'}}};
  const read = async (args) => {
    assert.equal(args.itemCursor, undefined);
    assert.equal(args.cursor, undefined);
    return {thread: host('work', 'idle', 3), page: {}, turns: [{id: 'turn', items: [
      {id: 'old', type: 'reasoning'}, {id: 'latest', type: 'agentMessage', phase: 'final_answer', text: '原验收'},
    ]}]};
  };
  const recovered = await changes({key: 'local:work', checkpoint}, {updatedAt: 3}, read);
  assert.equal(recovered.result, 'changed');
  assert.equal(recovered.snippets[0].item_id, 'latest');
  assert.equal(recovered.checkpoint.stamp, 3);
  const missing = await changes({key: 'local:work', checkpoint}, {updatedAt: 3}, async () =>
    ({thread: host('work', 'idle', 3), page: {}, turns: [{id: 'turn', items: [
      {id: 'old', type: 'reasoning'}, {id: 'tool', type: 'commandExecution'},
    ]}]}));
  assert.equal(missing.result, 'unknown');
  assert.deepEqual(missing.checkpoint.anchor, checkpoint.anchor);
  assert.deepEqual(missing.snippets, []);
});

async function wholeArea(mixed) {
  const ids = Array.from({length: 23}, (_, index) => `chat-${index}`);
  const selected = ids.slice(0, mixed ? 20 : ids.length);
  const picked = new Set(selected);
  const snapshot = {
    revision: 1, selection_revision: 0, sections: [{id: "pinned", count: ids.length}],
    selected: selected.map((id) => ({key: `local:${id}`, checkpoint: mixed && id === "chat-2"
      ? {stamp: 2, anchor: {turn: "previous-turn", item: "previous-item"}} : null})),
    choices: Object.fromEntries(ids.map((id) => [`local:${id}`, {chat_id: id, selected: picked.has(id),
      policy: picked.has(id) ? "registered" : "excluded"}])),
  };
  const requests = [];
  let inFlight = 0;
  let peak = 0;
  let committed;
  const batch = await runPatrol({
    native: {
      async list() {
        const pinnedThreads = ids.map((id) => host(id));
        return reply({sections: [{sectionId: "pinned", name: "Pinned",
          itemKeys: ids.map((id) => `codex:thread:local:${id}`)}], pinnedThreads, threads: []});
      },
      async read(args) {
        const id = args.threadId;
        assert.ok(picked.has(id));
        requests.push([id, args.includeTurns !== false]);
        const thread = host(id, mixed && id === "chat-1" ? "notLoaded" : "idle");
        if (args.includeTurns === false) return reply({thread});
        peak = Math.max(peak, ++inFlight);
        try {
          await new Promise(setImmediate);
          if (mixed && id === "chat-3") throw new Error("host timeout");
          return reply({thread, page: {}, turns: [{id: `turn-${id}`, items: [
            {id: `result-${id}`, type: "agentMessage", phase: "final_answer", text: "最新成果"},
          ]}]});
        } finally {
          inFlight--;
        }
      },
    },
    async local(action, payload) {
      if (action !== "finish") return snapshot;
      committed = payload;
      return {revision: 2};
    },
  });
  assert.equal(Object.values(batch.groups).flat().length, ids.length);
  assert.equal(Object.keys(committed.rows).length, picked.size);
  assert.equal(peak, 6);
  return {batch, requests};
}

test('one invocation reads evidence for every one of 23 changed entries', async () => {
  const {batch} = await wholeArea(false);
  assert.equal(batch.metrics.outer_calls, 1);
  assert.equal(batch.metrics.status_requests, 23);
  assert.equal(batch.metrics.history_requests, 23);
  assert.equal(batch.groups.changed.length, 23);
  assert.equal(batch.groups.deferred, undefined);
  for (const row of batch.groups.changed) assert.equal(row.snippets[0].item_id, row.key.replace("local:", "result-"));
});

test('a mixed whole area skips excluded and unchanged history and isolates a failed read', async () => {
  const {batch, requests} = await wholeArea(true);
  assert.equal(batch.metrics.status_requests, 20);
  assert.equal(batch.metrics.history_requests, 18);
  assert.equal(batch.groups.changed.length, 17);
  assert.equal(batch.groups.unknown.length, 2);
  assert.equal(batch.groups.unchanged.length, 1);
  assert.equal(batch.groups.skipped.length, 3);
  assert.ok(!requests.some(([id, history]) => history && (id === "chat-1" || id === "chat-2")));
  assert.ok(batch.groups.unknown.some((row) => row.key === "local:chat-3" && row.reason === "正文读取失败"));
  assert.equal(batch.groups.deferred, undefined);
});

function longArea(ids, readPage) {
  const state = {revision: 1, selection_revision: 0, sections: [{id: "pinned", count: ids.length}],
    selected: ids.map((id) => ({key: `local:${id}`, checkpoint: {stamp: 1,
      anchor: {turn: `turn-${id}`, item: `old-${id}`}}})),
    choices: Object.fromEntries(ids.map((id) => [`local:${id}`, {chat_id: id, selected: true, policy: "registered"}]))};
  const calls = [];
  const native = {
    async list() {
      const pinnedThreads = ids.map((id) => host(id));
      return reply({sections: [{sectionId: "pinned", name: "Pinned",
        itemKeys: ids.map((id) => `codex:thread:local:${id}`)}], pinnedThreads, threads: []});
    },
    async read(args) {
      if (args.includeTurns === false) return reply({thread: host(args.threadId)});
      const page = Number(args.itemCursor?.split(":").at(-1) ?? 1);
      calls.push({id: args.threadId, page});
      return readPage(args.threadId, page);
    },
  };
  let saved;
  const local = async (action, packet) => {
    if (action !== "finish") return state;
    saved = packet;
    return {revision: 2};
  };
  return {native, local, calls, saved: () => saved};
}

function messagePage(id, page, finalPage) {
  const turnId = `turn-${id}`;
  const nextItemCursor = page === finalPage ? null : `${id}:${page + 1}`;
  const items = [
    ...(page === finalPage ? [{id: `old-${id}`, type: "reasoning"}] : []),
    {id: `result-${id}-${page}`, type: "agentMessage", phase: "final_answer", text: `第 ${page} 页成果`},
  ];
  return reply(page === 1 ? {thread: host(id), page: {}, turns: [{id: turnId, items, nextItemCursor}]}
    : {threadId: id, turnId, items, nextItemCursor});
}

test('first pages cover the area before continuations; 7 pages fit one round despite a failed and slow chat', async () => {
  const ids = ['long', 'failed', 'slow', 'short-a', 'short-b', 'short-c', 'short-d', 'short-e', 'short-f'];
  const fixture = longArea(ids, async (id, page) => {
    if (id === 'slow' && page === 2) return new Promise(() => {});
    await new Promise(setImmediate);
    if (id === 'failed' && page === 4) throw new Error('host failed after three pages');
    return messagePage(id, page, id.startsWith('short') ? 1 : 7);
  });
  const batch = await runPatrol({...fixture, readBudgetMs: 1_500, requestTimeoutMs: 100});
  assert.deepEqual(fixture.calls.slice(0, ids.length), ids.map((id) => ({id, page: 1})));
  assert.deepEqual(fixture.calls.filter((call) => call.id === 'long').map((call) => call.page), [1, 2, 3, 4, 5, 6, 7]);
  assert.equal(batch.metrics.outer_calls, 1);
  assert.equal(batch.metrics.history_timeouts, 1);
  const full = batch.groups.changed.find((row) => row.key === 'local:long');
  assert.equal(full.snippets[0].item_id, 'result-long-1');
  assert.equal(fixture.saved().checkpoints['local:long'].anchor.item, 'result-long-1');
  for (const id of ['failed', 'slow']) {
    const unknown = batch.groups.unknown.find((row) => row.key === `local:${id}`);
    assert.equal(unknown.complete, false);
    assert.deepEqual(unknown.snippets, []);
    assert.equal(fixture.saved().checkpoints[`local:${id}`].anchor.item, `old-${id}`);
  }
  const slow = batch.trace.find((call) => call.key === 'local:slow' && call.result === 'timeout');
  assert.ok(batch.trace.filter((call) => call.key === 'local:long' && call.group === 'history_requests')
    .every((call) => call.end_ms <= slow.end_ms));
});

test('round cutoff keeps an unfinished real cursor and leaves other successful evidence complete', async () => {
  const fixture = longArea(['limited', 'short'], async (id, page) => {
    if (id === 'limited' && page === 2) return new Promise(() => {});
    return messagePage(id, page, id === 'short' ? 1 : 7);
  });
  const batch = await runPatrol({...fixture, readBudgetMs: 100, requestTimeoutMs: 1_000});
  const incomplete = batch.groups.deferred[0];
  assert.equal(incomplete.key, 'local:limited');
  assert.equal(incomplete.reason, '正文读取达到本轮时限');
  assert.equal(incomplete.complete, false);
  assert.deepEqual(incomplete.snippets, []);
  assert.equal(fixture.saved().checkpoints['local:limited'].anchor.item, 'old-limited');
  assert.equal(fixture.saved().checkpoints['local:limited'].pending.itemCursor, 'limited:2');
  assert.equal(batch.groups.changed[0].key, 'local:short');
});
