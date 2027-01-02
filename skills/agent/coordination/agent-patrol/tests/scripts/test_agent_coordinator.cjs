const mockJournal = require('./mock_journal.js');
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {inspectTargets, validateBatch, dispatchBatch, dispatchCodeMode, dispatchExplicitCodeMode} = require('../../scripts/agent_coordinator.js');

const reply = (payload) => ({content: [{type: 'text', text: JSON.stringify(payload)}]});
const context = {
  schema: 'dashboard-agent-context/v1', round_id: '2026-12-18T03:00:00Z/7', selection_revision: 4,
  conversations: [
    {target_key: 'local:agent-a', selected: true, updated_at: 1, status: 'idle'},
    {target_key: 'local:agent-b', selected: true, updated_at: 1, status: 'active'},
    {target_key: 'local:excluded', selected: false, status: 'idle'},
  ],
};
const assignment = (target_key, task_key, stage_id = 'stage-1') => ({
  target_key, task_key, stage_id, prompt: `按验收条件推进 ${task_key}。`,
});
const batch = (assignments, extra = {}) => ({
  schema: 'dashboard-agent-dispatch/v1', batch_id: 'batch-7', round_id: context.round_id,
  selection_revision: context.selection_revision, assignments, ...extra,
});
const thread = (id, status = 'idle', items = [], hostId = 'local') => ({thread: {
  id, kind: 'codex', hostId, updatedAt: 1, status: {type: status},
}, turns: [{items}]});

test('dry-run previews one merged message per selected target and never sends', async () => {
  let sends = 0;
  const result = await dispatchBatch({
    async mcp__codex_app__read_thread({threadId}) { return reply(thread(threadId)); },
    async mcp__codex_app__send_message_to_thread() { sends++; return reply({}); },
  }, context, batch([assignment('local:agent-a', 'todo-41') ]));
  assert.equal(result.mode, 'dry_run');
  assert.equal(result.assignments[0].status, 'ready');
  assert.match(result.assignments[0].message, /\[dashboard-task:todo-41\|stage:stage-1\]/);
  assert.equal(sends, 0);
});
test('local journal uses the installed script directory and a separate project state directory', async () => {
  const calls = [];
  const patches = [];
  const tools = {
    async exec_command(args) {
      calls.push(args);
      if (args.cmd.startsWith('Test-Path')) return {exit_code: 0, output: 'True'};
      return {exit_code: 0, output: JSON.stringify({items: [{marker: '[dashboard-task:todo-41|stage:stage-1]', claimed: true}]})};
    },
    async apply_patch(patch) { patches.push(patch); return {isError: false}; },
  };
  const journal = await require('../../scripts/agent_coordinator.js').localJournal(tools, {
    repo: 'C:/projects/demo',
    python: 'C:/tools/python.exe',
    scriptDirectory: 'C:/Users/example/.codex/skills/agent-patrol/scripts',
    stateDirectory: 'C:/projects/demo/.tmp/agent-patrol/dispatch',
  });
  const result = await journal.claim([{marker: '[dashboard-task:todo-41|stage:stage-1]', target_key: 'local:agent-a'}]);
  assert.equal(result.items[0].claimed, true);
  assert.match(calls[0].cmd, /C:\/projects\/demo\/\.tmp\/agent-patrol\/dispatch/);
  assert.match(calls[1].cmd, /C:\/Users\/example\/.codex\/skills\/agent-patrol\/scripts\/agent_dispatch_state\.py/);
  assert.match(calls[1].cmd, /C:\/projects\/demo\/\.tmp\/agent-patrol\/dispatch\/dispatch\.json/);
  assert.equal(patches.length, 2, 'request record is added and removed around the CLI call');
});

test('live-pinned dispatch trusts the returned pinned roster and matching metadata at 50 entries', async () => {
  const liveContext = {...context, scope_source: 'live-pinned'};
  const liveBatch = batch([assignment('local:agent-a', 'todo-41')]);
  let reads = 0, sends = 0;
  const tools = {
    async mcp__codex_app__list_threads() {
      const ids = Array.from({length: 50}, (_, i) => `thread-${i}`);
      ids[0] = 'agent-a';
      return reply({sections: [{sectionId: 'pinned', itemKeys: ids.map(id => `codex:thread:local:${id}`)}],
        pinnedThreads: ids.map(id => ({...thread(id).thread, updatedAt: 1}))});
    },
    async mcp__codex_app__read_thread() { reads++; return reply(thread('agent-a')); },
    async mcp__codex_app__send_message_to_thread() { sends++; return reply({}); },
  };
  const result = await dispatchBatch(tools, liveContext, liveBatch, {mode: 'dry_run'});
  assert.equal(result.assignments[0].status, 'ready');
  assert.equal(reads, 1);
  assert.equal(sends, 0);
});

test('explicit-target inspection returns bounded JSON without Dashboard scope or service', async () => {
  let reads = 0;
  const result = await inspectTargets({
    async mcp__codex_app__read_thread({threadId, turnLimit}) {
      reads++;
      assert.equal(threadId, 'agent-a');
      assert.equal(turnLimit, 3);
      return reply({...thread(threadId, 'idle', [
        {type: 'userMessage', id: 'user-1', content: [{type: 'text', text: '只做合成 ACK 测试'}]},
        {type: 'agentMessage', id: 'reply-1', phase: 'final_answer', text: '已完成 ACK 测试'},
      ]), thread: {...thread(threadId).thread, title: 'Test Agent', updatedAt: 123}});
    },
  }, [{hostId: 'local', threadId: 'agent-a'}]);
  assert.equal(reads, 1);
  assert.equal(result.source, 'explicit-targets');
  assert.equal(result.conversations[0].status, 'idle');
  assert.equal(result.conversations[0].updated_at, 123);
  assert.equal(result.conversations[0].snippets.length, 2);
});

test('explicit target inspection accepts a remote-control host id containing a colon', async () => {
  const hostId = 'remote-control:env_synthetic';
  let seen;
  const result = await inspectTargets({async mcp__codex_app__read_thread(args) {
    seen = args;
    return reply({...thread(args.threadId, 'idle', [], hostId).thread, thread: {
      ...thread(args.threadId, 'idle', [], hostId).thread, updatedAt: 7,
    }, turns: []});
  }}, [{hostId, threadId: 'sample-a'}]);
  assert.equal(seen.hostId, hostId);
  assert.equal(seen.threadId, 'sample-a');
  assert.equal(result.conversations[0].target_key, `${hostId}:sample-a`);
  const checked = validateBatch({...result, selection_revision: 0, conversations: result.conversations.map(row => ({...row, selected: true}))}, {
    schema: 'dashboard-agent-dispatch/v1', batch_id: 'remote-batch', round_id: result.round_id, selection_revision: 0,
    assignments: [assignment(`${hostId}:sample-a`, 'remote-task')],
  });
  assert.equal(checked[0].hostId, hostId);
  assert.equal(checked[0].threadId, 'sample-a');
  await assert.rejects(() => inspectTargets({async mcp__codex_app__read_thread() { assert.fail('invalid host must be rejected before reading'); }},
    [{hostId: 'remote-control:bad/host', threadId: 'sample-a'}]), /有效的 hostId/);
});

test('one orchestration inspects 33 targets while keeping only the configured number in flight', async () => {
  const targets = Array.from({length: 33}, (_, i) => ({hostId: 'local', threadId: `target-${i}`}));
  let active = 0, peak = 0, reads = 0;
  const result = await inspectTargets({async mcp__codex_app__read_thread({threadId}) {
    reads++;
    peak = Math.max(peak, ++active);
    await new Promise(setImmediate);
    active--;
    return reply({...thread(threadId).thread, thread: {...thread(threadId).thread, updatedAt: 1},
      page: {order: 'newest_first'}, turns: [{id: 'turn-1', items: [{type: 'agentMessage', id: 'reply-1', phase: 'final_answer', text: 'ok'}]}]});
  }}, targets, {concurrency: 6});
  assert.equal(reads, 33);
  assert.equal(result.conversations.length, 33);
  assert.ok(result.conversations.every(row => row.complete));
  assert.ok(peak <= 6);
});

test('one synthetic 52-target live-pinned orchestration drains every assignment with bounded concurrency', async () => {
  const ids = Array.from({length: 52}, (_, i) => `target-${i}`);
  const keys = ids.map(id => `local:${id}`);
  const liveContext = {schema: 'dashboard-agent-context/v1', round_id: 'round-52', selection_revision: 0,
    scope_source: 'live-pinned', conversations: keys.map(target_key => ({target_key, selected: true, updated_at: 1, status: 'idle'}))};
  const authorisation = {user_approved: true, source_message_ref: 'synthetic current user turn',
    quote: '仅用于模拟的52个合成目标', approved_targets: keys};
  const liveBatch = {schema: 'dashboard-agent-dispatch/v1', batch_id: 'synthetic-52', round_id: 'round-52',
    selection_revision: 0, authorization: authorisation,
    assignments: keys.map((target_key, i) => assignment(target_key, `synthetic-task-${i}`))};
  let reads = 0, sends = 0, active = 0, peak = 0;
  const tools = {
    async mcp__codex_app__list_threads() {
      return reply({sections: [{sectionId: 'pinned', itemKeys: ids.map(id => `codex:thread:local:${id}`)}],
        pinnedThreads: ids.map(id => ({...thread(id).thread, updatedAt: 1}))});
    },
    async mcp__codex_app__read_thread({threadId}) {
      reads++; peak = Math.max(peak, ++active);
      await new Promise(setImmediate);
      active--;
      return reply({...thread(threadId).thread, thread: {...thread(threadId).thread, updatedAt: 1}, turns: []});
    },
    async mcp__codex_app__send_message_to_thread() { sends++; await new Promise(setImmediate); return reply({accepted: true}); },
  };
  const result = await dispatchBatch(tools, liveContext, liveBatch, {mode: 'send', journal: mockJournal(), confirm: false, concurrency: 6});
  assert.equal(reads, 52);
  assert.equal(sends, 52);
  assert.equal(result.assignments.length, 52);
  assert.ok(result.assignments.every(row => row.status === 'accepted_by_tool' && row.delivery_status === 'unconfirmed'));
  assert.ok(peak <= 6, `expected bounded concurrency, observed ${peak}`);
});

test('a missing roster metadata row blocks only its assignment while verified targets proceed', async () => {
  const liveContext = {...context, scope_source: 'live-pinned', conversations: [
    {target_key: 'local:agent-a', selected: true, updated_at: 1, status: 'idle'},
    {target_key: 'local:agent-b', selected: true, updated_at: 1, status: 'idle'},
  ]};
  const liveBatch = batch([assignment('local:agent-a', 'verified-task'), assignment('local:agent-b', 'missing-task')]);
  let reads = 0;
  const result = await dispatchBatch({
    async mcp__codex_app__list_threads() { return reply({
      sections: [{sectionId: 'pinned', itemKeys: ['codex:thread:local:agent-a', 'codex:thread:local:agent-b']}],
      pinnedThreads: [{...thread('agent-a').thread, updatedAt: 1}],
    }); },
    async mcp__codex_app__read_thread({threadId}) { reads++; return reply(thread(threadId)); },
    async mcp__codex_app__send_message_to_thread() { assert.fail('dry run must not send'); },
  }, liveContext, liveBatch, {mode: 'dry_run'});
  assert.equal(reads, 1);
  assert.equal(result.assignments[0].status, 'ready');
  assert.equal(result.assignments[1].status, 'blocked');
  assert.match(result.assignments[1].reason, /元数据/);
});

test('standalone Code Mode path accepts an explicit read context and blocks stale context', async () => {
  let sends = 0;
  const explicitContext = {...context, source: 'explicit-targets', conversations: [
    {target_key: 'local:agent-a', selected: true, status: 'idle', updated_at: 123},
  ]};
  const result = await dispatchExplicitCodeMode({
    async mcp__codex_app__read_thread({threadId}) { return reply({...thread(threadId).thread, thread: {
      ...thread(threadId).thread, updatedAt: 123,
    }, turns: []}); },
    async mcp__codex_app__send_message_to_thread() { sends++; return reply({}); },
  }, {context: explicitContext, batch: batch([assignment('local:agent-a', 'todo-41')])});
  assert.equal(result.assignments[0].status, 'ready');
  assert.equal(sends, 0);
  const stale = await dispatchExplicitCodeMode({
    async mcp__codex_app__read_thread({threadId}) { return reply({...thread(threadId).thread, thread: {
      ...thread(threadId).thread, updatedAt: 124,
    }, turns: []}); },
    async mcp__codex_app__send_message_to_thread() { sends++; return reply({}); },
  }, {context: explicitContext, batch: batch([assignment('local:agent-a', 'todo-41')])});
  assert.equal(stale.assignments[0].status, 'stale_context');
  assert.equal(sends, 0);
});

test('live sending requires explicit approval before reading or sending', async () => {
  let reads = 0;
  await assert.rejects(() => dispatchBatch({
    async mcp__codex_app__read_thread() { reads++; return reply({}); },
    async mcp__codex_app__send_message_to_thread() { assert.fail('must not send'); },
  }, context, batch([assignment('local:agent-a', 'todo-41')]), {mode: 'send'}), /明确授权/);
  assert.equal(reads, 0);
});

test('live dispatch sends eligible assignments concurrently and reports exact recipients', async () => {
  let sends = 0;
  let active = 0;
  let peak = 0;
  const authorization = {user_approved: true, source_message_ref: 'current user turn', quote: '请把任务派发给这些 Agent',
    approved_targets: ['local:agent-a', 'local:agent-b']};
  const result = await dispatchBatch({
    async mcp__codex_app__read_thread({threadId}) { return reply(thread(threadId, threadId === 'agent-b' ? 'active' : 'idle')); },
    async mcp__codex_app__send_message_to_thread({threadId}) {
      sends++;
      active++;
      peak = Math.max(peak, active);
      await new Promise(setImmediate);
      active--;
      return reply({accepted: threadId});
    },
  }, context, batch([assignment('local:agent-a', 'todo-41'), assignment('local:agent-b', 'todo-43')], {authorization}),
  {mode: 'send', journal: mockJournal()});
  assert.equal(sends, 2);
  assert.ok(peak > 1);
  assert.deepEqual(result.assignments.map((row) => row.status), ['accepted_by_tool', 'accepted_by_tool']);
});

test('the local dispatch journal prevents a second live send for the same task stage', async () => {
  let claims = 0;
  let sends = 0;
  const authorization = {user_approved: true, source_message_ref: 'current user turn', quote: '请将这项任务派发给指定 Agent',
    approved_targets: ['local:agent-a']};
  const tools = {
    async mcp__codex_app__read_thread({threadId}) { return reply(thread(threadId)); },
    async mcp__codex_app__send_message_to_thread() { sends++; return reply({accepted: true}); },
  };
  const journal = {
    async claim(items) {
      claims++;
      return {items: items.map((item) => ({marker: item.marker, claimed: claims === 1,
        status: claims === 1 ? 'pending' : 'accepted_by_tool', reason: 'already sent'}))};
    },
    async finish(items) { assert.equal(items[0].status, 'accepted_by_tool'); },
  };
  const plan = batch([assignment('local:agent-a', 'todo-41')], {authorization});
  const first = await dispatchBatch(tools, context, plan, {mode: 'send', journal});
  const second = await dispatchBatch(tools, context, plan, {mode: 'send', journal});
  assert.equal(first.assignments[0].status, 'accepted_by_tool');
  assert.equal(second.assignments[0].status, 'duplicate');
  assert.equal(sends, 1);
});

test('Code Mode refuses a stale context receipt before touching recipient threads', async () => {
  let targetReads = 0;
  const tools = {
    async apply_patch() { return {}; },
    async exec_command({cmd}) {
      if (cmd.includes('scripts/patrol_batch.js')) return {exit_code: 0,
        output: fs.readFileSync(require.resolve('../../scripts/patrol_batch.js'), 'utf8')};
      return {exit_code: 0, output: JSON.stringify({current: false, receipt: {round_id: 'old'}})};
    },
    async mcp__codex_app__read_thread() { targetReads++; return reply({}); },
    async mcp__codex_app__send_message_to_thread() { assert.fail('must not send'); },
  };
  await assert.rejects(() => dispatchCodeMode(tools, {repo: 'D:/repo', scope: 'D:/scope.json', ledger: 'D:/ledger.md',
    python: 'python', context: {...context, receipt: {round_id: context.round_id}},
    batch: batch([assignment('local:agent-a', 'todo-41')])}), /回执已变化/);
  assert.equal(targetReads, 0);
});

test('recent dispatch marker blocks duplicate work and unselected or unknown targets are rejected', async () => {
  let sends = 0;
  const marker = '[dashboard-task:todo-41|stage:stage-1]';
  const duplicate = await dispatchBatch({
    async mcp__codex_app__read_thread({threadId}) { return reply(thread(threadId, 'idle', [
      {type: 'userMessage', content: [{type: 'text', text: marker}]},
    ])); },
    async mcp__codex_app__send_message_to_thread() { sends++; return reply({}); },
  }, context, batch([assignment('local:agent-a', 'todo-41')]));
  assert.equal(duplicate.assignments[0].status, 'duplicate');
  assert.equal(sends, 0);
  assert.throws(() => validateBatch(context, batch([assignment('local:excluded', 'todo-9')])), /本轮已勾选/);
  assert.throws(() => validateBatch({...context, conversations: [
    {target_key: 'local:agent-a', selected: true, status: 'unknown'},
  ]}, batch([assignment('local:agent-a', 'todo-41')])), /未知或不可读状态/);
  assert.throws(() => validateBatch(context, batch([
    assignment('local:agent-a', 'todo-41'), assignment('local:agent-a', 'todo-42'),
  ])), /每个目标一轮只发送/);
});
