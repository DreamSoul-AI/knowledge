const test = require('node:test');
const assert = require('node:assert/strict');
const {inspectTargets, validateBatch, dispatchBatch} = require('../../scripts/agent_coordinator.js');

const reply = data => ({content: [{type: 'text', text: JSON.stringify(data)}]});
const target = {hostId: 'local', threadId: 'work'};
function page({id = 'work', host = 'local', state = 'notLoaded', stamp = 1,
  turnId = 'turn-1', turnStatus = 'completed', error = null, extraTurn = {}, extraThread = {}} = {}) {
  return {thread: {id, kind: 'codex', hostId: host, updatedAt: stamp,
    status: {type: state}, ...extraThread}, page: {order: 'newest_first'}, turns: [
    {id: turnId, status: turnStatus, error, startedAt: 10, completedAt: 20,
      items: [{id: 'user-1', type: 'userMessage', content: [{type: 'text', text: 'Synthetic authorized local phase'}]},
        {id: 'answer-1', type: 'agentMessage', phase: 'final_answer', text: 'Previous phase result'}], ...extraTurn},
  ]};
}
const read = packet => ({async mcp__codex_app__read_thread() {return reply(packet);}});

test('pagination version drift preserves raw active observation without stale public final', async () => {
  const previous = await inspect();
  const head = page({stamp: 2, state: 'active', turnId: 'new-running', turnStatus: 'inProgress'});
  head.page.nextCursor = 'older-page';
  const newer = page({stamp: 3, state: 'active', turnId: 'older-not-a-head'});
  let calls = 0;
  const current = await inspectTargets({async mcp__codex_app__read_thread(args) {
    calls++;
    if (!args.includeTurns && !args.cursor) return reply(head);
    return reply(args.cursor ? newer : head);
  }}, [target], {previous});
  const row = current.conversations[0];
  assert.equal(calls, 3); assert.equal(row.complete, false);
  assert.equal(row.host_state, 'active'); assert.equal(row.observed_updated_at, 3);
  assert.equal(row.observed_latest_turn, null); // Historical page is not the latest turn.
  assert.equal(row.last_assistant_msg, null); assert.equal(row.resume_eligibility, null);
  assert.equal(row.last_verified_evidence.last_assistant_msg.text, 'Previous phase result');
});

test('same-version page failure preserves independently observed latest turn metadata', async () => {
  const previous = await inspect();
  const head = page({stamp: 2, state: 'active', turnId: 'new-running', turnStatus: 'inProgress'});
  head.page.nextCursor = 'older-page';
  const current = await inspectTargets({async mcp__codex_app__read_thread(args) {
    if (args.cursor) throw new Error('synthetic pagination transport failure');
    return reply(head);
  }}, [target], {previous});
  const row = current.conversations[0];
  assert.equal(row.host_state, 'active'); assert.equal(row.observed_latest_turn.id, 'new-running');
  assert.equal(row.observed_latest_turn.status, 'inProgress');
  assert.equal(row.complete, false); assert.equal(row.last_assistant_msg, null);
});

test('malformed empty active flags never create resume qualification', async () => {
  const context = await inspect(page({extraThread: {status: {type: 'notLoaded', activeFlags: ''}}}));
  assert.equal(context.conversations[0].resume_eligibility.eligible, false);
  assert.throws(() => validateBatch(context, plan(context)), /状态/);
});
async function inspect(packet = page()) {return inspectTargets(read(packet), [{hostId: packet.thread.hostId, threadId: packet.thread.id}]);}
function plan(context, ids = context.conversations.map(r => r.target_key)) {
  return {schema: 'dashboard-agent-dispatch/v1', batch_id: 'isolated-notloaded',
    round_id: context.round_id, selection_revision: context.selection_revision,
    authorization: {user_approved: true, source_message_ref: 'synthetic-current-user-message',
      quote: 'Synthetic user authorizes these exact targets only', approved_targets: ids},
    assignments: ids.map(target_key => ({target_key, task_key: 'synthetic-resume', stage_id: 'next-phase',
      prompt: 'Synthetic local task; never use native tools in this suite'}))};
}
function journal() {
  const pending = new Set();
  return {claims: [], finishes: [],
    async claim(items) {this.claims.push(items); return {items: items.map(item => {
      const claimed = !pending.has(item.marker); pending.add(item.marker); return {marker: item.marker, claimed};
    })};},
    async finish(items) {this.finishes.push(items); return {updated: items.length};},
  };
}

test('local notLoaded has an explicit terminal qualification without becoming idle', async () => {
  const context = await inspect(); const row = context.conversations[0];
  assert.equal(row.status, 'unknown'); assert.equal(row.host_state, 'notLoaded');
  assert.equal(row.complete, true); assert.equal(row.resume_eligibility.eligible, true);
  assert.equal(row.latest_turn.status, 'completed');
  const assignments = validateBatch(context, plan(context));
  assert.equal(assignments[0].resume_required, true);
  const result = await dispatchBatch(read(page()), context, plan(context), {idleOnly: true});
  assert.equal(result.assignments[0].status, 'ready'); assert.equal(result.assignments[0].live_status, 'notLoaded');
});

test('unchanged cache refreshes terminal metadata and does not use the old final as runtime status', async () => {
  const previous = await inspect(); const calls = [];
  const context = await inspectTargets({async mcp__codex_app__read_thread(args) {
    calls.push(args); return reply(args.includeTurns === false ? {thread: page().thread}
      : page({turnStatus: 'inProgress', extraTurn: {completedAt: null}}));
  }}, [target], {previous});
  const row = context.conversations[0];
  assert.equal(row.reused, true); assert.equal(row.complete, true); assert.equal(row.latest_turn.status, 'inProgress');
  assert.equal(row.resume_eligibility.eligible, false);
  assert.deepEqual(row.snippets, previous.conversations[0].snippets);
  assert.equal(calls.length, 2); assert.equal(calls[1].turnLimit, 1); assert.equal(calls[1].itemLimit, 1);
  assert.equal(calls[1].maxOutputCharsPerItem, 0);
  assert.throws(() => validateBatch(context, plan(context)), /未知或不可读/);
});

test('an unchanged notLoaded cache can qualify again from fresh terminal metadata', async () => {
  const previous = await inspect(); let bodyReads = 0;
  const context = await inspectTargets({async mcp__codex_app__read_thread(args) {
    if (args.includeTurns === false) return reply({thread: page().thread});
    bodyReads++; assert.equal(args.turnLimit, 1); return reply(page());
  }}, [target], {previous});
  assert.equal(bodyReads, 1); assert.equal(context.conversations[0].resume_eligibility.eligible, true);
});

for (const [name, packet] of [
  ['in-progress turn', page({turnStatus: 'inProgress'})],
  ['failed turn', page({turnStatus: 'failed'})],
  ['interrupted turn', page({turnStatus: 'interrupted'})],
  ['error on completed turn', page({error: {message: 'synthetic error'}})],
  ['unknown completion time', page({extraTurn: {completedAt: null}})],
  ['backwards completion time', page({extraTurn: {completedAt: 9}})],
  ['missing version', page({extraThread: {updatedAt: null}})],
  ['active flag', page({extraThread: {status: {type: 'notLoaded', activeFlags: ['waitingOnApproval']}}})],
  ['remote notLoaded', page({host: 'remote-control:synthetic'})],
  ['unknown runtime', page({state: 'unknown'})], ['paused runtime', page({state: 'paused'})],
  ['error runtime', page({state: 'error'})],
]) test(`${name} is not a local terminal resume qualification`, async () => {
  const context = await inspect(packet);
  assert.equal(context.conversations[0].resume_eligibility.eligible, false);
  assert.throws(() => validateBatch(context, plan(context)), /未知或不可读/);
});

test('missing error metadata is not assumed to be an explicit empty error', async () => {
  const packet = page(); delete packet.turns[0].error;
  const context = await inspect(packet);
  assert.equal(context.conversations[0].latest_turn.error_known, false);
  assert.equal(context.conversations[0].resume_eligibility.eligible, false);
});

test('an empty latest turn cannot qualify from an older final result', async () => {
  const packet = page({extraTurn: {items: []}}); packet.turns.push(page({turnId: 'old-turn'}).turns[0]);
  const context = await inspect(packet);
  assert.equal(context.conversations[0].latest_turn.id, 'turn-1');
  assert.equal(context.conversations[0].latest_turn_id, 'old-turn');
  assert.equal(context.conversations[0].resume_eligibility.eligible, false);
});

test('a body pagination gap is never qualified', async () => {
  const packet = page({extraTurn: {nextItemCursor: 'more-items'}});
  const context = await inspectTargets(read(packet), [target], {pageLimit: 1});
  assert.equal(context.conversations[0].complete, false);
  assert.equal(context.conversations[0].resume_eligibility.eligible, false);
});

test('cached latest turn identity or source version changes invalidate old public evidence', async () => {
  for (const packet of [page({turnId: 'turn-2'}), page({stamp: 2})]) {
    const previous = await inspect();
    const context = await inspectTargets({async mcp__codex_app__read_thread(args) {
      return reply(args.includeTurns === false ? {thread: page().thread} : packet);
    }}, [target], {previous});
    const row = context.conversations[0];
    assert.equal(row.complete, false); assert.equal(row.host_state, 'notLoaded');
    assert.equal(row.resume_eligibility, null); assert.equal(row.last_assistant_msg, null);
  }
});

test('cache qualification rechecks fresh active flags even if version and type do not change', async () => {
  const previous = await inspect();
  const context = await inspectTargets({async mcp__codex_app__read_thread(args) {
    return reply(args.includeTurns === false ? {thread: page().thread}
      : page({extraThread: {status: {type: 'notLoaded', activeFlags: ['running']}}}));
  }}, [target], {previous});
  assert.equal(context.conversations[0].resume_eligibility.eligible, false);
});

test('read failure retains only observed raw state and labels old public evidence historical', async () => {
  const previous = await inspect();
  for (const metadataFails of [false, true]) {
    const context = await inspectTargets({async mcp__codex_app__read_thread(args) {
      if (!metadataFails && args.includeTurns === false) return reply({thread: page().thread});
      throw new Error('synthetic native read failure');
    }}, [target], {previous});
    const row = context.conversations[0];
    assert.equal(row.status, 'unknown'); assert.equal(row.complete, false);
    assert.equal(row.host_state, metadataFails ? null : 'notLoaded');
    assert.equal(row.last_observed_host_state, 'notLoaded'); assert.equal(row.resume_eligibility, null);
    assert.equal(row.last_assistant_msg, null); assert.deepEqual(row.snippets, []);
    assert.equal(row.last_verified_evidence.last_assistant_msg.text, 'Previous phase result');
  }
});

test('an unqualified failed target does not stop an independent idle target', async () => {
  const context = await inspectTargets({async mcp__codex_app__read_thread({threadId}) {
    if (threadId === 'work') throw new Error('unreadable target');
    return reply(page({id: threadId, state: 'idle'}));
  }}, [target, {hostId: 'local', threadId: 'other'}]);
  const result = await dispatchBatch(read(page({id: 'other', state: 'idle'})), context, plan(context), {idleOnly: true});
  assert.deepEqual(result.assignments.map(x => x.status), ['blocked', 'ready']);
});

test('resume send requires real authorization and the same journal', async () => {
  const context = await inspect(); let sends = 0;
  const tools = {...read(page()), async mcp__codex_app__send_message_to_thread() {sends++; return reply({});}};
  const noAuth = plan(context); delete noAuth.authorization;
  await assert.rejects(() => dispatchBatch(tools, context, noAuth, {mode: 'send'}), /明确授权/);
  const result = await dispatchBatch(tools, context, plan(context), {mode: 'send'});
  assert.equal(result.assignments[0].status, 'blocked'); assert.match(result.assignments[0].reason, /持久派发台账/);
  assert.equal(sends, 0);
});

test('resume claims once, rechecks before sending and confirms a genuinely new execution turn', async () => {
  const context = await inspect(); const log = []; const state = journal(); let sent = false;
  const tools = {async mcp__codex_app__read_thread() {
    log.push('read'); return reply(sent ? page({state: 'active', stamp: 2, turnId: 'new-turn', turnStatus: 'inProgress',
      extraTurn: {items: [{id: 'started', type: 'commandExecution'}]}}) : page());
  }, async mcp__codex_app__send_message_to_thread(args) {
    log.push('send'); sent = true; assert.equal(args.threadId, 'work'); assert.equal(args.hostId, 'local');
    return reply({threadId: 'work', turnId: 'new-turn'});
  }};
  const claim = state.claim.bind(state); state.claim = async items => {log.push('claim'); return claim(items);};
  const result = await dispatchBatch(tools, context, plan(context), {mode: 'send', idleOnly: true, journal: state});
  assert.deepEqual(log, ['read', 'claim', 'read', 'send', 'read']);
  assert.equal(result.assignments[0].status, 'accepted_by_tool'); assert.equal(result.assignments[0].delivery_status, 'started');
  assert.equal(state.claims.length, 1); assert.equal(state.finishes.length, 1);
});

for (const changed of [page({state: 'active'}), page({stamp: 2}), page({turnId: 'new-turn'}),
  page({turnStatus: 'inProgress'}), page({id: 'wrong-identity'})]) {
  test(`post-claim race blocks send (${changed.thread.id}/${changed.thread.status.type}/${changed.thread.updatedAt}/${changed.turns[0].id}/${changed.turns[0].status})`, async () => {
    const context = await inspect(); const state = journal(); let reads = 0, sends = 0;
    const result = await dispatchBatch({async mcp__codex_app__read_thread() {return reply(++reads === 1 ? page() : changed);},
      async mcp__codex_app__send_message_to_thread() {sends++;}}, context, plan(context), {mode: 'send', journal: state});
    const outcome = result.assignments[0];
    assert.equal(outcome.status, 'needs_reconcile'); assert.equal(outcome.send_not_attempted, true);
    assert.equal(sends, 0); assert.equal(state.claims.length, 1); assert.equal(state.finishes.length, 1);
  });
}

test('a newly observed duplicate marker after claim is not sent or automatically unlocked', async () => {
  const context = await inspect(); const state = journal(); let reads = 0, sends = 0;
  const duplicate = page(); duplicate.turns[0].items[1].text = '[dashboard-task:synthetic-resume|stage:next-phase]';
  const tools = {async mcp__codex_app__read_thread() {return reply(++reads === 1 ? page() : duplicate);},
    async mcp__codex_app__send_message_to_thread() {sends++;}};
  const result = await dispatchBatch(tools, context, plan(context), {mode: 'send', journal: state});
  assert.equal(result.assignments[0].pre_send_status, 'duplicate'); assert.equal(sends, 0);
  assert.equal(state.finishes[0][0].status, 'needs_reconcile');
});

test('unknown send remains reconciliable and a second attempt never sends again', async () => {
  const context = await inspect(); const state = journal(); let sends = 0;
  const tools = {...read(page()), async mcp__codex_app__send_message_to_thread() {sends++; throw new Error('unknown transport result');}};
  const first = await dispatchBatch(tools, context, plan(context), {mode: 'send', journal: state});
  assert.equal(first.assignments[0].status, 'needs_reconcile'); assert.equal(first.assignments[0].send_not_attempted, false);
  const second = await dispatchBatch(tools, context, plan(context), {mode: 'send', journal: state});
  assert.equal(second.assignments[0].status, 'duplicate'); assert.equal(sends, 1);
});

test('old completed turn returned after send is never counted as the new stage starting', async () => {
  const context = await inspect();
  const result = await dispatchBatch({...read(page()), async mcp__codex_app__send_message_to_thread() {
    return reply({threadId: 'work', turnId: 'turn-1'});
  }}, context, plan(context), {mode: 'send', journal: journal()});
  assert.equal(result.assignments[0].delivery_status, 'unconfirmed');
  assert.match(result.assignments[0].readback_error, /旧回合/);
});

test('post-claim metadata read failure records affirmative unsent evidence and cannot retry', async () => {
  const context = await inspect(); const state = journal(); let reads = 0, sends = 0;
  const tools = {async mcp__codex_app__read_thread() {
    if (++reads === 2) throw new Error('synthetic pre-send read failure');
    return reply(page());
  }, async mcp__codex_app__send_message_to_thread() {sends++;}};
  const first = await dispatchBatch(tools, context, plan(context), {mode: 'send', journal: state});
  assert.equal(first.assignments[0].status, 'needs_reconcile');
  assert.equal(first.assignments[0].send_attempted, false);
  assert.equal(first.assignments[0].send_not_attempted, true);
  const second = await dispatchBatch(tools, context, plan(context), {mode: 'send', journal: state});
  assert.equal(second.assignments[0].status, 'duplicate'); assert.equal(sends, 0);
});

test('finishing a carried body scan refreshes terminal metadata instead of trusting its old head', async () => {
  const prior = await inspect();
  const head = page({stamp: 2, turnId: 'new-head'}); head.page.nextCursor = 'old-page';
  const pending = await inspectTargets(read(head), [target], {previous: prior, pageLimit: 1});
  assert.equal(pending.conversations[0].complete, false);
  const old = page({stamp: 2});
  let terminalProbes = 0;
  const current = await inspectTargets({async mcp__codex_app__read_thread(args) {
    if (args.cursor) return reply(old);
    if (args.includeTurns) {terminalProbes++; return reply(page({stamp: 2, turnId: 'new-head', turnStatus: 'inProgress'}));}
    return reply(head);
  }}, [target], {previous: pending});
  const row = current.conversations[0];
  assert.equal(terminalProbes, 1); assert.equal(row.complete, true);
  assert.equal(row.latest_turn.status, 'inProgress'); assert.equal(row.resume_eligibility.eligible, false);
});

for (const [name, mutate] of [
  ['turn hasMore without cursor', p => {p.page.hasMore = true; p.page.nextCursor = null;}],
  ['turn hasMore false with cursor', p => {p.page.hasMore = false; p.page.nextCursor = 'contradiction';}],
  ['turn hasMore nonboolean', p => {p.page.hasMore = 'true'; p.page.nextCursor = 'cursor';}],
  ['turn cursor not string', p => {p.page.nextCursor = 7;}],
  ['turn cursor empty', p => {p.page.nextCursor = ' ';}],
  ['turn order unknown', p => {p.page.order = 'unordered';}],
  ['item hasMore without cursor', p => {p.turns[0].hasMore = true; p.turns[0].nextItemCursor = null;}],
  ['item hasMore false with cursor', p => {p.turns[0].hasMore = false; p.turns[0].nextItemCursor = 'contradiction';}],
  ['item hasMore nonboolean', p => {p.turns[0].hasMore = 1;}],
  ['item cursor wrong type', p => {p.turns[0].nextItemCursor = false;}],
]) {
  test(`inconsistent external pagination blocks inspection and dispatch: ${name}`, async () => {
    const bad = page(); mutate(bad);
    const context = await inspect(bad); const row = context.conversations[0];
    assert.equal(row.complete, false); assert.equal(row.resume_eligibility, null);
    assert.equal(row.body_pagination_checked, false);
    const state = journal(); let sends = 0;
    const result = await dispatchBatch({...read(bad), async mcp__codex_app__send_message_to_thread() {sends++;}},
      context, plan(context), {mode: 'send', idleOnly: true, journal: state});
    assert.equal(result.assignments[0].status, 'blocked'); assert.equal(sends, 0); assert.equal(state.claims.length, 0);
  });
}

for (const stamp of [-1, null, '100']) {
  test(`invalid version cannot qualify, cache or send: ${String(stamp)}`, async () => {
    const context = await inspect(page({stamp}));
    assert.equal(context.conversations[0].resume_eligibility.eligible, false);
    assert.throws(() => validateBatch(context, plan(context)), /状态/);
    const state = journal(); let sends = 0;
    const result = await dispatchBatch({...read(page({stamp})), async mcp__codex_app__send_message_to_thread() {sends++;}},
      context, plan(context), {mode: 'send', journal: state});
    assert.equal(result.assignments[0].status, 'blocked'); assert.equal(sends, 0); assert.equal(state.claims.length, 0);
  });
}

test('zero is a nonnegative source version and consistent explicit terminal pagination qualifies', async () => {
  const p = page({stamp: 0}); p.page.hasMore = false; p.page.nextCursor = null;
  p.turns[0].hasMore = false; p.turns[0].nextItemCursor = null;
  const context = await inspect(p);
  assert.equal(context.conversations[0].resume_eligibility.eligible, true);
  assert.equal(validateBatch(context, plan(context))[0].resume_required, true);
});

test('a pre-fix cached body is re-read instead of inheriting unchecked pagination', async () => {
  const previous = await inspect(); delete previous.conversations[0].body_pagination_checked;
  delete previous.conversations[0].checkpoint.pagination_checked; // Neither validation marker existed in V1.
  let fullReads = 0;
  const current = await inspectTargets({async mcp__codex_app__read_thread(args) {
    if (args.includeTurns) {fullReads++; assert.equal(args.turnLimit, 1); assert.equal(args.itemLimit, 100);}
    return reply(page());
  }}, [target], {previous});
  assert.equal(fullReads, 1); assert.equal(current.conversations[0].reused, false);
  assert.equal(current.conversations[0].body_pagination_checked, true);
  assert.equal(current.conversations[0].resume_eligibility.eligible, true);
});

test('unchanged cache still rejects inconsistent latest-turn metadata', async () => {
  const previous = await inspect(); const bad = page(); bad.page.hasMore = true;
  const current = await inspectTargets({async mcp__codex_app__read_thread(args) {
    return reply(args.includeTurns ? bad : page());
  }}, [target], {previous});
  assert.equal(current.conversations[0].complete, false);
  assert.equal(current.conversations[0].resume_eligibility, null);
});

test('item continuation response cannot omit a cursor after declaring more', async () => {
  const p = page(); p.turns[0].hasMore = true; p.turns[0].nextItemCursor = 'older-items';
  const context = await inspectTargets({async mcp__codex_app__read_thread(args) {
    return reply(args.itemCursor ? {threadId: 'work', turnId: 'turn-1', hasMore: true} : p);
  }}, [target]);
  assert.equal(context.conversations[0].complete, false);
  assert.match(context.conversations[0].reason, /hasMore/);
});

for (const phase of ['preflight', 'post-claim']) {
  for (const kind of ['pagination', 'negative-version']) {
    test(`${phase} rejects newly invalid ${kind} without sending`, async () => {
      const context = await inspect(); const state = journal(); let reads = 0, sends = 0;
      const bad = page();
      if (kind === 'pagination') bad.turns[0].hasMore = true;
      else bad.thread.updatedAt = -1;
      const tools = {async mcp__codex_app__read_thread() {
        reads++; return reply(phase === 'preflight' || reads > 1 ? bad : page());
      }, async mcp__codex_app__send_message_to_thread() {sends++;}};
      const result = await dispatchBatch(tools, context, plan(context), {mode: 'send', journal: state});
      const outcome = result.assignments[0];
      assert.equal(outcome.status, phase === 'preflight' ? 'blocked' : 'needs_reconcile');
      assert.equal(sends, 0); assert.equal(state.claims.length, phase === 'preflight' ? 0 : 1);
      if (phase === 'post-claim') assert.equal(outcome.send_not_attempted, true);
    });
  }
}

test('batch qualification independently rejects negative versions and unchecked cached body proof', async () => {
  const context = await inspect(); const row = context.conversations[0];
  row.updated_at = -1; row.resume_eligibility.updated_at = -1;
  assert.equal(row.resume_eligibility.eligible, true); // A stale supplied proof cannot bypass batch checks.
  assert.throws(() => validateBatch(context, plan(context)), /状态/);
  row.updated_at = 1; row.resume_eligibility.updated_at = 1; delete row.body_pagination_checked;
  assert.throws(() => validateBatch(context, plan(context)), /状态/);
});

test('a failed page preserves the validated checkpoint requirement on the next unloaded recovery round', async () => {
  const previous = await inspect();
  const head = page({stamp: 2, turnId: 'new-head'}); head.page.nextCursor = 'old-page';
  const failed = await inspectTargets({async mcp__codex_app__read_thread(args) {
    if (args.cursor) throw new Error('synthetic page failure'); return reply(head);
  }}, [target], {previous});
  assert.equal(failed.conversations[0].complete, false);
  const bounded = await inspectTargets(read(head), [target], {previous: failed, pageLimit: 1});
  const row = bounded.conversations[0];
  assert.equal(row.complete, false); assert.equal(row.resume_eligibility.eligible, false);
  assert.equal(row.checkpoint.anchor.turn, 'turn-1');
  assert.equal(row.checkpoint.pending.turnCursor, 'old-page');
});
