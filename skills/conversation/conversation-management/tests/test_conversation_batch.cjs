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

test('idle and active need valid versions at inspection and before claim', async () => {
  for (const state of ['idle', 'active']) {
    for (const invalid of [undefined, null, -1, '7', Infinity]) {
      let version = invalid, sends = 0, claims = 0;
      const tools = {
        async mcp__codex_app__read_thread() {
          return reply({thread: {id: 'one', hostId: 'local', kind: 'codex',
            status: {type: state}, updatedAt: version},
          page: {order: 'newest_first', hasMore: false, nextCursor: null},
          turns: [{id: 'turn', items: [{id: 'a', type: 'agentMessage', phase: 'final_answer', text: 'done'}]}]});
        },
        async mcp__codex_app__send_message_to_thread() { sends++; },
      };
      const journal = {async claim() { claims++; throw new Error('unexpected claim'); }, async finish() {}};
      const inspect = () => api.inspectTargets(tools, [target('one')]);
      const send = async context => (await api.dispatchBatch(tools, context, plan(context),
        {mode: 'send', journal})).assignments[0];
      const bad = await inspect();
      assert.equal(bad.conversations[0].result, 'gap');
      assert.equal(bad.window_complete, false);
      version = 0;
      assert.equal((await send(bad)).status, 'blocked');
      const good = await inspect();
      assert.equal(good.window_complete, true);
      assert.equal(good.history_complete, true);
      version = invalid;
      assert.equal((await send(good)).status, 'blocked');
      assert.equal(claims, 0); assert.equal(sends, 0);
    }
  }
});

test('bounded first window retains older cursor separately across reuse and increments', async () => {
  let version = 1, bodies = 0;
  const tools = {async mcp__codex_app__read_thread(args) {
    assert.equal(args.cursor, undefined);
    const thread = {kind:'codex', hostId:'local', id:'one', updatedAt:version, status:{type:'idle'}};
    if (!args.includeTurns) return reply({thread});
    bodies++;
    const items = [{id:'a',type:'agentMessage',phase:'final_answer',text:'a'}];
    if (version === 2) items.push({...items[0],id:'b',text:'b'});
    return reply({thread, page:{order:'newest_first',hasMore:true,nextCursor:'older-'+version},
      turns:[{id:'turn',items}]});
  }};
  let previous;
  for (version of [1,1,2]) {
    previous = await api.inspectTargets(tools, [target('one')], {previous});
    const row = previous.conversations[0];
    assert.equal(previous.window_complete, true);
    assert.equal(previous.history_complete, false);
    assert.equal(row.history_complete, false);
    assert.deepEqual(row.checkpoint.history,{complete:false,older_cursor:'older-1',source_version:1});
  }
  assert.equal(bodies, 2);
  assert.equal(previous.conversations[0].latest_item_id, 'b');
});

test('missing journal does not create a folder or allow a first send', async () => {
  const {tools, sent} = backend();
  const context = await api.inspectTargets(tools,[target('one')]);
  const commands = [];
  tools.exec_command = async ({cmd}) => {commands.push(cmd);return {exit_code:0,output:'False'};};
  await assert.rejects(api.dispatchExplicitCodeMode(tools,{context,batch:plan(context),mode:'send',
    repo:'mock',scriptDirectory:'mock/scripts',stateDirectory:'mock/state',python:'python'}),/缺少原持久/);
  assert.equal(commands.length, 1); assert.match(commands[0], /^Test-Path /);
  assert.deepEqual(sent, []);
});
