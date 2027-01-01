const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const api = require('../scripts/conversation_batch.js');

const target = threadId => ({hostId: 'local', threadId});
const reply = value => ({content: [{type: 'text', text: JSON.stringify(value)}]});
function backend() {
  const sent = [], reads = [], state = new Map();
  const tools = {
    async mcp__codex_app__read_thread({threadId, includeOutputs}) {
      assert.equal(includeOutputs, false);
      reads.push(threadId);
      if (state.get(threadId) === 'gap') throw Error('fake unavailable');
      return reply({
        thread: {kind: 'codex', hostId: 'local', id: threadId, updatedAt: 7,
          status: {type: state.get(threadId) || 'idle'}},
        page: {order: 'newest_first'},
        turns: [{id: 'turn', items: [
          {id: 'u', type: 'userMessage', content: [{type: 'text', text: 'public question'}]},
          {id: 'h', type: 'agentMessage', phase: 'internal', text: 'private fixture'},
          {id: 't', type: 'commandExecution', text: 'private fixture'},
          {id: 'a', type: 'agentMessage', phase: 'final_answer', text: 'public answer'},
        ]}],
      });
    },
    async mcp__codex_app__send_message_to_thread({threadId}) {
      sent.push(threadId);
      if (threadId === 'lost') throw Error('fake lost receipt');
      return reply({accepted: true});
    },
  };
  const records = new Map();
  const journal = {
    async claim(items) {
      return {items: items.map(({marker}) => {
        if (records.has(marker)) return {marker, status: records.get(marker), claimed: false};
        records.set(marker, 'pending');
        return {marker, claimed: true};
      })};
    },
    async finish([{marker, status}]) { records.set(marker, status); return {updated: 1}; },
  };
  return {tools, sent, reads, journal, state};
}

function plan(context) {
  const keys = context.conversations.map(r => r.target_key);
  return {schema: 'dashboard-agent-dispatch/v1', batch_id: 'mock', round_id: context.round_id,
    selection_revision: context.selection_revision,
    authorization: {user_approved: true, source_message_ref: 'mock approval', quote: 'mock isolated operation',
      approved_targets: keys},
    assignments: keys.map(target_key => ({target_key, stage_id: 'check', task_key: target_key, prompt: 'mock'}))};
}

test('explicit reader runs without Node or a roster and returns public text only', async () => {
  const record = {exports: {}};
  vm.runInNewContext(fs.readFileSync(require.resolve('../scripts/conversation_batch.js'), 'utf8'),
    {module: record}, {timeout: 1000});
  const {tools, sent, reads} = backend();
  const context = await record.exports.inspectTargets(tools, [target('one')]);
  assert.deepEqual(reads, ['one']);
  assert.match(JSON.stringify(context), /public question/);
  assert.match(JSON.stringify(context), /public answer/);
  assert.doesNotMatch(JSON.stringify(context), /private fixture/);
  const batch = plan(context);
  const dry = await api.dispatchExplicitCodeMode(tools, {context, batch});
  assert.equal(dry.assignments[0].status, 'ready');
  const result = await api.dispatchBatch(tools, context, batch, {mode: 'send'});
  assert.equal(result.assignments[0].status, 'blocked');
  batch.authorization.approved_targets = [];
  await assert.rejects(api.dispatchExplicitCodeMode(tools, {context, batch, mode: 'send'}), /授权/);
  batch.assignments[0].target_key = 'local:outside';
  await assert.rejects(api.dispatchExplicitCodeMode(tools, {context, batch}), /目标/);
  assert.deepEqual(sent, []);
});

test('partial gap can be filled without replaying success, lost receipt, paused or unknown', async () => {
  const {tools, sent, reads, journal, state} = backend();
  state.set('gap', 'gap');
  state.set('unknown', 'unknown');
  const targets = ['good', 'gap', 'lost', 'hold', 'unknown'].map(target);
  const options = {pausedKeys: ['local:hold']};
  const before = await api.inspectTargets(tools, targets, options);
  const send = ctx => api.dispatchBatch(tools, ctx, plan(ctx), {mode: 'send', journal});
  const statuses = result => result.assignments.map(row => row.status);
  assert.deepEqual(statuses(await send(before)),
    ['accepted_by_tool', 'blocked', 'needs_reconcile', 'blocked', 'blocked']);
  state.delete('gap');
  const after = await api.inspectTargets(tools, targets, {...options, previous: before});
  reads.length = 0;
  assert.deepEqual(statuses(await send(after)),
    ['duplicate', 'accepted_by_tool', 'needs_reconcile', 'blocked', 'blocked']);
  assert.ok(reads.includes('lost'));
  assert.deepEqual(sent.sort(), ['gap', 'good', 'lost']);
});

test('a pinned context must go through the patrol guard', async () => {
  const {tools, sent} = backend();
  const context = await api.inspectTargets(tools, [target('restricted')]);
  context.scope_source = 'live-pinned';
  await assert.rejects(api.dispatchExplicitCodeMode(tools, {context, batch: plan(context)}), /巡检/);
  assert.deepEqual(sent, []);
});
