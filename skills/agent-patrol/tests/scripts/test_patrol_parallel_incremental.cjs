const test = require('node:test');
const assert = require('node:assert/strict');
const {inspectTargets, inspectPinned, dispatchBatch, runIncrementalCodeMode} = require('../../scripts/agent_coordinator.js');
const {runPatrol, changes} = require('../../scripts/patrol_batch.js');

const reply = (payload) => ({content: [{type: 'text', text: JSON.stringify(payload)}]});
const target = (id) => ({hostId: 'local', threadId: id});
const host = (id, stamp = 1, state = 'idle') => ({id, kind: 'codex', hostId: 'local', updatedAt: stamp, status: {type: state}});
const result = (id, text = id) => ({id, type: 'agentMessage', phase: 'final_answer', text});
const page = (id, stamp, items, extra = {}) => ({thread: host(id, stamp), page: {order: 'newest_first'},
  turns: [{id: 'turn', items, ...extra}]});
function deferred() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return {promise, resolve, reject};
}
const flush = () => new Promise(setImmediate);

test('incremental reads reuse unchanged public evidence without a body request', async () => {
  const calls = [];
  const tools = {async mcp__codex_app__read_thread(args) {
    calls.push(args);
    return reply(args.includeTurns === false ? {thread: host('stable')}
      : page('stable', 1, [result('latest')]));
  }};
  const first = await inspectTargets(tools, [target('stable')]);
  assert.equal(calls[0].turnLimit, 3, 'first inspection retains the old bounded read contract');
  calls.length = 0;
  const second = await inspectTargets(tools, [target('stable')], {previous: first});
  assert.equal(calls.length, 1);
  assert.equal(calls[0].includeTurns, false);
  assert.deepEqual(second.conversations[0].snippets, first.conversations[0].snippets);
  assert.equal(second.conversations[0].latest_item_id, 'latest');
});

test('newest-first pages reach the anchor and advance again without losing the newest result', async () => {
  let stamp = 1;
  const calls = [];
  const tools = {async mcp__codex_app__read_thread(args) {
    calls.push(args);
    if (args.includeTurns === false) return reply({thread: host('moving', stamp)});
    if (stamp === 1) return reply(page('moving', 1, [result('old')]));
    if (stamp === 2 && !args.itemCursor) return reply(page('moving', 2,
      [result('middle'), result('newest')], {nextItemCursor: 'older'}));
    if (stamp === 2) {
      assert.equal(args.itemCursor, 'older');
      return reply({threadId: 'moving', turnId: 'turn',
        items: [result('old'), result('older-new')], nextItemCursor: null});
    }
    return reply(page('moving', 3, [result('newest'), result('next')]));
  }};
  const first = await inspectTargets(tools, [target('moving')]);
  stamp = 2;
  const second = await inspectTargets(tools, [target('moving')], {previous: first});
  assert.ok(calls.some((args) => args.itemCursor === 'older'), 'must bridge back to the trusted anchor');
  assert.equal(second.conversations[0].latest_item_id, 'newest');
  assert.ok(second.conversations[0].snippets.some((entry) => entry.item_id === 'newest'));
  stamp = 3;
  calls.length = 0;
  const third = await inspectTargets(tools, [target('moving')], {previous: second});
  assert.equal(third.conversations[0].latest_item_id, 'next');
  assert.ok(!calls.some((args) => args.itemCursor), 'the new checkpoint must avoid re-reading already bridged pages');
});

test('native newest-first turn order keeps the newest result rather than the oldest turn', async () => {
  const context = await inspectTargets({async mcp__codex_app__read_thread() {
    return reply({thread: host('ordered'), page: {order: 'newest_first'}, turns: [
      {id: 'new-turn', items: [result('new-result')]},
      {id: 'old-turn', items: [result('old-result')]},
    ]});
  }}, [target('ordered')]);
  assert.equal(context.conversations[0].latest_turn_id, 'new-turn');
  assert.equal(context.conversations[0].latest_item_id, 'new-result');
  assert.equal(context.conversations[0].last_assistant_msg.item_id, 'new-result');
});

test('one failed inspection does not destroy another target or mutate the previous cache', async () => {
  let fail = false;
  const tools = {async mcp__codex_app__read_thread(args) {
    if (fail && args.threadId === 'bad') throw new Error('synthetic read failure');
    return reply(args.includeTurns === false ? {thread: host(args.threadId)}
      : page(args.threadId, 1, [result(`result-${args.threadId}`)]));
  }};
  const targets = [target('good'), target('bad')];
  const first = await inspectTargets(tools, targets);
  const frozen = JSON.stringify(first);
  fail = true;
  const second = await inspectTargets(tools, targets, {previous: first});
  assert.equal(JSON.stringify(first), frozen);
  assert.equal(second.conversations.find((row) => row.target_key === 'local:good').latest_item_id, 'result-good');
  assert.equal(second.conversations.find((row) => row.target_key === 'local:bad').status, 'unknown');
});

test('a bounded incremental gap retains its trusted anchor and resumes the actual next page', async () => {
  let stamp = 1;
  const calls = [];
  const tools = {async mcp__codex_app__read_thread(args) {
    calls.push(args);
    if (args.includeTurns === false) return reply({thread: host('bounded', stamp)});
    if (stamp === 1) return reply(page('bounded', 1, [result('anchor')]));
    if (args.itemCursor) {
      assert.equal(args.itemCursor, 'next-page');
      return reply({threadId: 'bounded', turnId: 'turn', items: [result('anchor'), result('bridge')]});
    }
    return reply(page('bounded', 2, [result('latest')], {nextItemCursor: 'next-page'}));
  }};
  const first = await inspectTargets(tools, [target('bounded')]);
  stamp = 2;
  const partial = await inspectTargets(tools, [target('bounded')], {previous: first, pageLimit: 1});
  assert.equal(partial.conversations[0].complete, false);
  assert.deepEqual(partial.conversations[0].checkpoint.anchor, first.conversations[0].checkpoint.anchor);
  assert.deepEqual(partial.conversations[0].snippets, []);
  assert.ok(partial.conversations[0].checkpoint.pending);
  calls.length = 0;
  const resumed = await inspectTargets(tools, [target('bounded')], {previous: partial, pageLimit: 1});
  assert.equal(resumed.conversations[0].complete, true);
  assert.equal(resumed.conversations[0].checkpoint.anchor.item, 'latest');
  assert.equal(calls.filter((args) => args.includeTurns !== false).length, 1);
  assert.equal(calls.find((args) => args.itemCursor)?.itemCursor, 'next-page');
});

test('native pinned inspection requires no Dashboard selection and reuses the prior context', async () => {
  let bodies = 0;
  const tools = {
    async mcp__codex_app__list_threads() { return reply({sections: [{sectionId: 'pinned',
      itemKeys: ['codex:thread:local:keep', 'codex:thread:local:self']}],
      pinnedThreads: [host('keep'), host('self')], threads: []}); },
    async mcp__codex_app__read_thread(args) {
      assert.equal(args.threadId, 'keep');
      if (args.includeTurns === false) return reply({thread: host('keep')});
      bodies++;
      return reply(page('keep', 1, [result('kept')]));
    },
  };
  const first = await inspectPinned(tools, {excludeKeys: ['local:self']});
  const second = await inspectPinned(tools, {excludeKeys: ['local:self'], previous: first});
  assert.equal(second.conversations.length, 1);
  assert.equal(second.conversations[0].target_key, 'local:keep');
  assert.equal(bodies, 1);
});

test('legacy nativeIdentity reads host IDs with colon-delimited namespaces intact', async () => {
  const hostId = 'remote-control:env_synthetic';
  const threadId = 'sample-a';
  const targetKey = `${hostId}:${threadId}`;
  let readArgs;
  const snapshot = {revision: 1, selection_revision: 0, sections: [{id: 'pinned'}],
    selected: [{key: targetKey}], choices: {[targetKey]: {chat_id: threadId, selected: true, policy: 'registered'}}};
  const nativeThread = {id: threadId, kind: 'codex', hostId, updatedAt: 1, status: {type: 'idle'}};
  const runResult = await runPatrol({native: {
    async list() { return reply({sections: [{sectionId: 'pinned', itemKeys: [`codex:thread:${targetKey}`]}],
      pinnedThreads: [nativeThread], threads: []}); },
    async read(args) {
      readArgs = args;
      return reply({thread: nativeThread, page: {order: 'newest_first'}, turns: [{id: 'turn-a',
        items: [result('reply-a')]}]});
    },
  }, async local(action, data) {
    if (action === 'finish') return {revision: 2, report: {round_id: data.round_id,
      selection_revision: 0, scope_revision: 2}};
    return snapshot;
  }, reuseSidebarStatus: true});
  assert.equal(readArgs.hostId, hostId);
  assert.equal(readArgs.threadId, threadId);
  assert.ok(runResult.trace.some(row => row.key === targetKey));
});

test('each cached round rediscovers current pinned membership, additions, removals and configured exclusions', async () => {
  let round = 0;
  const listCalls = [];
  const bodyReads = new Map();
  const tools = {
    async mcp__codex_app__list_threads(args) {
      listCalls.push(args);
      round++;
      const ids = round === 1 ? ['keep', 'remove', 'personal-exclusion'] : round === 2
        ? ['keep', 'new', 'personal-exclusion'] : ['keep', 'new', 'remove', 'personal-exclusion'];
      return reply({
        sections: [{sectionId: 'pinned', itemKeys: ids.map(id => `codex:thread:local:${id}`)}],
        pinnedThreads: ids.map(id => host(id, 1)),
        threads: [],
      });
    },
    async mcp__codex_app__read_thread({threadId, includeTurns}) {
      if (includeTurns !== false) bodyReads.set(threadId, (bodyReads.get(threadId) ?? 0) + 1);
      return reply(includeTurns === false
        ? {thread: host(threadId, 1)}
        : page(threadId, 1, [result(`latest-${threadId}`)]));
    },
  };
  const first = await inspectPinned(tools, {concurrency: 2});
  const second = await inspectPinned(tools, {
    previous: first,
    excludeKeys: ['local:personal-exclusion'],
    concurrency: 2,
  });
  assert.equal(listCalls.length, 2, 'current pinned membership is fetched again on the cached round');
  assert.deepEqual(second.conversations.map(row => row.target_key).sort(), ['local:keep', 'local:new']);
  assert.equal(second.conversations.some(row => row.target_key === 'local:remove'), false);
  assert.equal(second.conversations.some(row => row.target_key === 'local:personal-exclusion'), false);
  assert.deepEqual(second.excluded_keys, ['local:personal-exclusion']);
  assert.ok(second.retained_checkpoints['local:remove'], 'removed target checkpoint stays recoverable');
  assert.ok(second.retained_checkpoints['local:personal-exclusion'], 'explicitly excluded target checkpoint stays recoverable');
  const third = await inspectPinned(tools, {previous: second, concurrency: 2});
  assert.equal(listCalls.length, 3);
  const restored = third.conversations.find(row => row.target_key === 'local:remove');
  const restoredExclusion = third.conversations.find(row => row.target_key === 'local:personal-exclusion');
  assert.equal(restored.result, 'unchanged');
  assert.equal(restored.reused, true);
  assert.equal(bodyReads.get('remove'), 1, 're-pinned target resumes its retained checkpoint instead of rereading the body');
  assert.equal(restoredExclusion.result, 'unchanged');
  assert.equal(bodyReads.get('personal-exclusion'), 1, 'removing a caller exclusion restores its retained checkpoint');
});

test('remote host cache filenames are filesystem-safe, collision-free and reused next round', async () => {
  const identities = [
    {hostId: 'remote:machine', threadId: 'thread_1'},
    {hostId: 'remote_machine', threadId: 'thread_1'},
  ];
  const keyForTarget = row => `${row.hostId}:${row.threadId}`;
  const cacheFiles = new Map();
  const targetPaths = [];
  let cachedContext = null, bodyReads = 0, metadataReads = 0;
  const tools = {
    async exec_command() { return {exit_code: 0, output: JSON.stringify(cachedContext)}; },
    async apply_patch(patch) {
      const path = patch.match(/^\*\*\* Add File: (.+)$/m)?.[1];
      const dataLine = patch.split(/\r?\n/).find(line => line.startsWith('+') && !line.startsWith('+++'));
      assert.ok(path && dataLine);
      const value = JSON.parse(dataLine.slice(1));
      cacheFiles.set(path, value);
      if (path.includes('/targets/')) targetPaths.push(path);
      if (path.endsWith('/context.json')) cachedContext = value;
      return {isError: false};
    },
    async mcp__codex_app__list_threads() {
      return reply({sections: [{sectionId: 'pinned', itemKeys: identities.map(row => `codex:thread:${keyForTarget(row)}`)}],
        pinnedThreads: identities.map(row => ({id: row.threadId, kind: 'codex', hostId: row.hostId,
          updatedAt: 1, status: {type: 'idle'}})), threads: []});
    },
    async mcp__codex_app__read_thread({hostId, threadId, includeTurns}) {
      assert.ok(identities.some(row => row.hostId === hostId && row.threadId === threadId));
      if (includeTurns === false) metadataReads++;
      else bodyReads++;
      const metadata = {id: threadId, kind: 'codex', hostId, updatedAt: 1, status: {type: 'idle'}};
      return reply(includeTurns === false ? {thread: metadata}
        : {thread: metadata, page: {order: 'newest_first'}, turns: [{id: 'turn-1', items: [result('reply-1')]}]});
    },
  };
  const first = await runIncrementalCodeMode(tools, {repo: 'D:/synthetic', cacheDirectory: 'D:/synthetic/cache'});
  const second = await runIncrementalCodeMode(tools, {repo: 'D:/synthetic', cacheDirectory: 'D:/synthetic/cache'});
  assert.equal(first.conversations.length, 2);
  assert.equal(second.conversations.length, 2);
  assert.equal(bodyReads, 2, 'unchanged second round should reuse body evidence');
  assert.equal(metadataReads, 2, 'second round still confirms each identity and update stamp');
  const filenames = targetPaths.map(path => path.slice(path.lastIndexOf('/') + 1));
  assert.equal(new Set(filenames).size, 2, 'colon and underscore host variants must not collide');
  assert.ok(filenames.every(name => /^[0-9a-f]+\.json$/.test(name)), 'Windows cache file names must contain no colon');
});

test('empty pinned scope is an observed empty round; missing metadata is isolated without freezing valid targets', async () => {
  const empty = await inspectPinned({
    async mcp__codex_app__list_threads() {
      return reply({sections: [{sectionId: 'pinned', itemKeys: []}], pinnedThreads: [], threads: []});
    },
  });
  assert.equal(empty.selected_count, 0);
  assert.deepEqual(empty.conversations, []);

  let reads = 0;
  const partial = await inspectPinned({
    async mcp__codex_app__list_threads() {
      return reply({sections: [{sectionId: 'pinned', itemKeys: ['codex:thread:local:missing', 'codex:thread:local:good']}],
        pinnedThreads: [host('good')], threads: []});
    },
    async mcp__codex_app__read_thread({threadId}) {
      reads++;
      return reply(page(threadId, 1, [threadId === 'missing' ? result('old-message') : result(`result-${threadId}`)]));
    },
  }, {previous: {conversations: [{target_key: 'local:missing', title: 'Prior entry', selected: true, status: 'idle',
    updated_at: 1, complete: true, result: 'changed', snippets: [{item_id: 'stale'}],
    checkpoint: {anchor: {turn: 'turn', item: 'old-message'}}}]}});
  assert.equal(reads, 1);
  assert.deepEqual(partial.conversations.map(row => row.target_key), ['local:good', 'local:missing']);
  const unknown = partial.conversations.find(row => row.target_key === 'local:missing');
  assert.equal(unknown.status, 'unknown');
  assert.deepEqual(unknown.snippets, []);
  assert.deepEqual(unknown.checkpoint.anchor, {turn: 'turn', item: 'old-message'});
  assert.equal(partial.scope_complete, false);
  assert.deepEqual(partial.scope_issues, [{target_key: 'local:missing', reason: 'missing-metadata'}]);

  const many = await inspectPinned({
    async mcp__codex_app__list_threads() {
      const ids = Array.from({length: 52}, (_, i) => `thread-${i}`);
      return reply({sections: [{sectionId: 'pinned', itemKeys: ids.map(id => `codex:thread:local:${id}`)}],
        pinnedThreads: ids.map(id => host(id, 1)), threads: []});
    },
    async mcp__codex_app__read_thread({threadId}) { return reply(page(threadId, 1, [result(`result-${threadId}`)])); },
  }, {concurrency: 6});
  assert.equal(many.conversations.length, 52);
  assert.equal(many.selected_count, 52);
  assert.equal(many.scope_complete, true);
  assert.deepEqual(many.scope_issues, []);
});

function plan(ids) {
  const context = {schema: 'dashboard-agent-context/v1', round_id: 'round', selection_revision: 0,
    conversations: ids.map((id) => ({target_key: `local:${id}`, selected: true, status: 'idle'}))};
  const batch = {schema: 'dashboard-agent-dispatch/v1', batch_id: 'parallel', round_id: 'round', selection_revision: 0,
    authorization: {user_approved: true, source_message_ref: 'synthetic current user turn',
      quote: '请把这些合成任务派发给指定目标', approved_targets: ids.map((id) => `local:${id}`)},
    assignments: ids.map((id) => ({target_key: `local:${id}`, task_key: `task-${id}`, stage_id: 'stage', prompt: '合成测试'}))};
  return {context, batch};
}

test('fast targets send, confirm and update while another target is still being checked', {timeout: 5000}, async () => {
  const slowRead = deferred(), fastUpdated = deferred();
  let released = false;
  const reads = new Map();
  const sent = new Set();
  const {context, batch} = plan(['slow', 'fast']);
  const run = dispatchBatch({
    async mcp__codex_app__read_thread({threadId}) {
      const count = (reads.get(threadId) ?? 0) + 1;
      reads.set(threadId, count);
      if (threadId === 'slow' && count === 1) await slowRead.promise;
      return reply(page(threadId, 1, sent.has(threadId)
        ? [{type: 'userMessage', id: 'receipt', content: [{type: 'text', text: `[dashboard-task:task-${threadId}|stage:stage]`}]}] : []));
    },
    async mcp__codex_app__send_message_to_thread({threadId}) { sent.add(threadId); return reply({accepted: true}); },
  }, context, batch, {mode: 'send', onUpdate: async (row) => {
    if (row.target_key === 'local:fast' && row.status === 'accepted_by_tool') {
      assert.equal(released, false);
      assert.ok(reads.get('fast') >= 2, 'readback must precede the completed update');
      fastUpdated.resolve();
    }
  }});
  try { await fastUpdated.promise; } finally { released = true; slowRead.resolve(); }
  const final = await run;
  assert.deepEqual(final.assignments.map((row) => row.status), ['accepted_by_tool', 'accepted_by_tool']);
  assert.ok(final.assignments.every((row) => ['started', 'delivered'].includes(row.delivery_status)));
});

test('sends overlap, journal calls serialize, and a failed update retains send evidence', {timeout: 5000}, async () => {
  const bothSending = deferred(), release = deferred();
  let sending = 0, journalActive = 0, finishCount = 0;
  const reads = new Map();
  const {context, batch} = plan(['a', 'b']);
  const journal = {
    async claim(items) {
      assert.equal(journalActive++, 0, 'journal claim/finish must not overlap');
      await flush();
      journalActive--;
      return {items: items.map((item) => ({marker: item.marker, claimed: true}))};
    },
    async finish() {
      assert.equal(journalActive++, 0, 'journal claim/finish must not overlap');
      await flush();
      journalActive--;
      finishCount++;
    },
  };
  const run = dispatchBatch({
    async mcp__codex_app__read_thread({threadId}) {
      reads.set(threadId, (reads.get(threadId) ?? 0) + 1);
      return reply(page(threadId, 1, []));
    },
    async mcp__codex_app__send_message_to_thread() {
      if (++sending === 2) bothSending.resolve();
      await release.promise;
      return reply({accepted: true});
    },
  }, context, batch, {mode: 'send', journal, onUpdate: async (row) => {
    if (row.target_key === 'local:a') throw new Error('synthetic projection failure');
  }});
  try { await bothSending.promise; } finally { release.resolve(); }
  const final = await run;
  assert.equal(sending, 2);
  assert.ok(finishCount >= 1);
  assert.ok(final.assignments.every((row) => row.status === 'accepted_by_tool'));
  assert.ok(final.assignments.every((row) => reads.get(row.target_key.split(':')[1]) >= 2));
  assert.match(JSON.stringify(final), /synthetic projection failure/);
  assert.ok(final.assignments.every((row) => row.delivery_status), 'send evidence survives projection failure');
});

test('a failed live check blocks only that target and never sends to it', async () => {
  const {context, batch} = plan(['bad', 'good']);
  const sent = [];
  const final = await dispatchBatch({
    async mcp__codex_app__read_thread({threadId}) {
      if (threadId === 'bad') throw new Error('synthetic unavailable');
      return reply(page(threadId, 1, []));
    },
    async mcp__codex_app__send_message_to_thread({threadId}) { sent.push(threadId); return reply({accepted: true}); },
  }, context, batch, {mode: 'send'});
  assert.deepEqual(sent, ['good']);
  assert.equal(final.assignments[0].status, 'blocked');
  assert.equal(final.assignments[1].status, 'accepted_by_tool');
});

test('one blocked projection does not serialize other targets completed updates', {timeout: 5000}, async () => {
  const aEntered = deferred(), bEntered = deferred(), release = deferred();
  const {context, batch} = plan(['a', 'b']);
  const run = dispatchBatch({
    async mcp__codex_app__read_thread({threadId}) { return reply(page(threadId, 1, [])); },
    async mcp__codex_app__send_message_to_thread() { return reply({accepted: true}); },
  }, context, batch, {mode: 'send', onUpdate: async (row) => {
    if (row.target_key === 'local:a') { aEntered.resolve(); await release.promise; }
    if (row.target_key === 'local:b') bEntered.resolve();
  }});
  try { await Promise.all([aEntered.promise, bEntered.promise]); } finally { release.resolve(); }
  const final = await run;
  assert.ok(final.assignments.every((row) => row.status === 'accepted_by_tool'));
});

function patrolFixture(ids, read) {
  const snapshot = {revision: 1, selection_revision: 0, sections: [{id: 'pinned'}],
    selected: ids.map((id) => ({key: `local:${id}`})),
    choices: Object.fromEntries(ids.map((id) => [`local:${id}`, {chat_id: id, selected: true, policy: 'registered'}]))};
  return {native: {
    async list() { return reply({sections: [{sectionId: 'pinned', name: 'Pinned',
      itemKeys: ids.map((id) => `codex:thread:local:${id}`)}], pinnedThreads: ids.map((id) => host(id)), threads: []}); },
    read,
  }, async local(action) { return action === 'finish' ? {revision: 2} : snapshot; }};
}

test('sidebar metadata reuse eliminates redundant status reads while retaining body evidence', async () => {
  const calls = [];
  const fixture = patrolFixture(['a', 'b'], async (args) => {
    calls.push(args);
    assert.notEqual(args.includeTurns, false, 'fresh sidebar status must replace the redundant metadata read');
    return reply(page(args.threadId, 1, [result(`result-${args.threadId}`)]));
  });
  const final = await runPatrol({...fixture, reuseSidebarStatus: true});
  assert.equal(final.metrics.status_requests, 0);
  assert.equal(final.metrics.history_requests, 2);
  assert.equal(final.groups.changed.length, 2);
  assert.equal(calls.length, 2);
});

test('patrol callback publishes a fast result while a slow target body is still outstanding', {timeout: 5000}, async () => {
  const slow = deferred(), published = deferred();
  let released = false;
  const fixture = patrolFixture(['slow', 'fast'], async (args) => {
    if (args.threadId === 'slow') await slow.promise;
    return reply(page(args.threadId, 1, [result(`result-${args.threadId}`)]));
  });
  const run = runPatrol({...fixture, concurrency: 2, reuseSidebarStatus: true, onUpdate: async (row) => {
    if (row.key === 'local:fast') {
      assert.equal(released, false);
      assert.equal(row.complete, true);
      assert.equal(row.snippets[0].item_id, 'result-fast');
      published.resolve();
    }
  }});
  try { await published.promise; } finally { released = true; slow.resolve(); }
  assert.equal((await run).groups.changed.length, 2);
});

test('patrol discards an old pending scan when the source stamp changed and restarts from the trusted anchor', async () => {
  const checkpoint = {stamp: 1, anchor: {turn: 'turn', item: 'old'}, pending: {
    stamp: 2, head: {turn: 'turn', item: 'obsolete-head'}, itemCursor: 'obsolete-page', itemTurn: 'turn',
    snippets: {result: {type: 'result', turn_id: 'turn', item_id: 'obsolete-head', text: 'old pending'}}, new_items: 1,
  }};
  const calls = [];
  const final = await changes({key: 'local:work', checkpoint}, {updatedAt: 3}, async (args) => {
    calls.push(args);
    assert.equal(args.itemCursor, undefined, 'a stale pending cursor would skip the new head');
    return page('work', 3, [result('old'), result('new-head')]);
  });
  assert.equal(calls.length, 1);
  assert.equal(final.complete, true);
  assert.equal(final.checkpoint.anchor.item, 'new-head');
  assert.equal(final.checkpoint.stamp, 3);
  assert.equal(final.snippets[0].item_id, 'new-head');
});

test('explicit inspection restarts a stale pending scan and retains newly arrived head evidence', async () => {
  let stamp = 1;
  const calls = [];
  const tools = {async mcp__codex_app__read_thread(args) {
    calls.push(args);
    if (args.includeTurns === false) return reply({thread: host('work', stamp)});
    if (stamp === 1) return reply(page('work', 1, [result('old')]));
    if (stamp === 2) return reply(page('work', 2, [result('pending-head')], {nextItemCursor: 'obsolete-page'}));
    assert.equal(args.itemCursor, undefined);
    return reply(page('work', 3, [result('old'), result('pending-head'), result('new-head')]));
  }};
  const first = await inspectTargets(tools, [target('work')]);
  stamp = 2;
  const pending = await inspectTargets(tools, [target('work')], {previous: first, pageLimit: 1});
  assert.equal(pending.conversations[0].complete, false);
  stamp = 3;
  calls.length = 0;
  const fresh = await inspectTargets(tools, [target('work')], {previous: pending});
  assert.equal(fresh.conversations[0].complete, true);
  assert.equal(fresh.conversations[0].latest_item_id, 'new-head');
  assert.equal(fresh.conversations[0].checkpoint.anchor.item, 'new-head');
  assert.ok(calls.every((args) => !args.itemCursor));
});

test('patrol respects the configured history concurrency rather than starting the whole roster', {timeout: 5000}, async () => {
  const twoStarted = deferred(), release = deferred();
  let active = 0, peak = 0;
  const started = [];
  const fixture = patrolFixture(['a', 'b', 'c'], async (args) => {
    started.push(args.threadId);
    peak = Math.max(peak, ++active);
    if (started.length === 2) twoStarted.resolve();
    await release.promise;
    active--;
    return reply(page(args.threadId, 1, [result(`result-${args.threadId}`)]));
  });
  const run = runPatrol({...fixture, reuseSidebarStatus: true, concurrency: 2});
  try { await twoStarted.promise; assert.deepEqual(started, ['a', 'b']); } finally { release.resolve(); }
  assert.equal((await run).groups.changed.length, 3);
  assert.equal(peak, 2);
});

test('incremental Code Mode reads one cache and writes each completed target before the shared merge', {timeout: 5000}, async () => {
  const slow = deferred(), fastWritten = deferred();
  let released = false, loads = 0;
  const writes = [];
  const tools = {
    async exec_command() { loads++; return {exit_code: 0, output: 'null'}; },
    async apply_patch(patch) {
      writes.push(patch);
      if (patch.includes('/targets/')) {
        assert.equal(released, false);
        assert.ok(!writes.some((value) => value.includes('/context.json')));
        fastWritten.resolve();
      }
      return {};
    },
    async mcp__codex_app__list_threads() { return reply({sections: [{sectionId: 'pinned',
      itemKeys: ['codex:thread:local:slow', 'codex:thread:local:fast']}],
      pinnedThreads: [host('slow'), host('fast')], threads: []}); },
    async mcp__codex_app__read_thread({threadId}) {
      if (threadId === 'slow') await slow.promise;
      return reply(page(threadId, 1, [result(`result-${threadId}`)]));
    },
  };
  const run = runIncrementalCodeMode(tools, {repo: 'D:/synthetic', cacheDirectory: 'D:/synthetic/cache'});
  try { await fastWritten.promise; } finally { released = true; slow.resolve(); }
  const final = await run;
  assert.equal(loads, 1);
  assert.equal(writes.length, 3);
  assert.match(writes.at(-1), /\/context.json/);
  assert.equal(final.conversations.length, 2);
  assert.equal(final.cache_path, 'D:/synthetic/cache/context.json');
});
