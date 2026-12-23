import assert from 'node:assert/strict';
import { test } from 'node:test';
import { xmlToMarkdown } from './node_modules/micloud-cli/dist/note/converter.js';
import { createNotebook } from './note.mjs';
import { readState } from './lineage.mjs';
const row = (title, checked = false) => '<input type="checkbox" indent="0" level="3"' + (checked ? ' checked="true"' : '') + ' />' + title;
const original = ['<text>01/05/2026</text>', row('共享事项'), row('无关历史'), '<text>01/06/2026</text>', row('共享事项', true), '<text>个人待办（持续）</text>', row('共享事项'), row('独立新增'), '<text>工作待办（持续）</text>', row('原工作段'), '<text><b>尾部原文 &amp; 格式</b></text>'].join('\r\n');
function fixture(content = original, transform = text => text) {
  let current = { content, setting: { themeId: 3 } }, writes = 0;
  const cloud = { read: async () => structuredClone(current), preserved: note => note.setting,
    async write(note, content) { assert.deepEqual(note, current); writes++; current = { ...note, content: transform(content) }; },
  };
  return { notebook: createNotebook({ cloud, month: '2026-01', title: '合成测试', xmlToMarkdown }),
    content: () => current.content, writes: () => writes, external: change => { current.content = change(current.content); } };
}
const personal = view => view.ongoing[0].rows[0];
const dated = view => view.days.find(day => day.date === '2026-01-06').rows[0];
const ref = (date, row) => ({ date, key: row.key, before: row.checked });
const states = view => [...view.days, ...view.ongoing].flatMap(day => day.rows.map(row => ({ date: day.date, key: row.key, checked: row.checked })));
const action = (view, row = dated(view), checked = !row.checked, date = '2026-01-06') => ({
  [date === 'personal' ? 'ongoing' : 'days']: [{ date, changes: [{ key: row.key, title: row.title, before: row.checked, checked }] }],
  lineageBefore: view.lineage, linkedBefore: states(view),
});
async function bind(f) {
  const view = await f.notebook.load();
  return f.notebook.save({ lineageBefore: view.lineage, bindings: [{ source: ref('personal', personal(view)), target: ref('2026-01-06', dated(view)) }] });
}
test('legacy read is byte preserving; binding existing unequal states changes no checkbox or historical segment', async () => {
  const f = fixture(); const view = await f.notebook.load();
  assert.equal(f.writes(), 0); assert.deepEqual(view.lineage, { version: 1, links: [], order: [] });
  const linked = await bind(f);
  assert.equal(personal(linked).checked, false); assert.equal(dated(linked).checked, true);
  assert.equal(f.content().split('<!--')[0], original + '\r\n');
  assert.equal(personal(linked).lineage, dated(linked).lineage);
});
test('linked checkbox changes only confirmed counterpart, preserving unrelated history and current caller input', async () => {
  const f = fixture(); let view = await bind(f); const payload = action(view, dated(view), false), before = structuredClone(payload);
  view = await f.notebook.save(payload); assert.deepEqual(payload, before);
  assert.equal(personal(view).checked, false); assert.equal(dated(view).checked, false);
  view = await f.notebook.save(action(view, personal(view), true, 'personal'));
  assert.equal(personal(view).checked, true); assert.equal(dated(view).checked, true);
  assert.equal(view.days.find(day => day.date === '2026-01-05').rows[0].checked, false);
  assert.ok(f.content().includes('<text>工作待办（持续）</text>\r\n' + row('原工作段') + '\r\n<text><b>尾部原文 &amp; 格式</b></text>'));
});
test('stale linked state and conflicting explicit decisions reject before write', async () => {
  const f = fixture(); const view = await bind(f), before = f.writes();
  f.external(text => text.replace(row('共享事项') + '\r\n' + row('独立新增'), row('共享事项', true) + '\r\n' + row('独立新增')));
  await assert.rejects(f.notebook.save(action(view, dated(view), false)), { status: 409 });
  assert.equal(f.writes(), before);
  const g = fixture(); const v = await bind(g);
  await assert.rejects(g.notebook.save({ ...action(v, dated(v), false), ongoing: [{ date: 'personal', changes: [{ ...ref('personal', personal(v)), title: personal(v).title, checked: true }] }] }), { status: 409 });
  assert.equal(g.writes(), 1);
});
test('known rename retargets persistent identity; external rename produces explicit conflict', async () => {
  const f = fixture(); let view = await bind(f); const source = personal(view), id = source.lineage;
  view = await f.notebook.save({ ongoing: [{ date: 'personal', changes: [{ ...ref('personal', source), title: source.title, renameTo: '明确改名' }] }] });
  assert.equal(personal(view).lineage, id); assert.notEqual(personal(view).key, source.key);
  view = await f.notebook.save(action(view, dated(view), false)); assert.equal(personal(view).title, '明确改名');
  f.external(text => text.replace(' />明确改名', ' />外部改名'));
  const fresh = await f.notebook.load();
  await assert.rejects(f.notebook.save(action(fresh, dated(fresh), true)), { status: 409 });
  assert.equal(readState(f.content()).links[0].id, id);
});
test('explicit delete detaches the requested copy, does not delete its source or other histories', async () => {
  const f = fixture(); const view = await bind(f), target = dated(view);
  const result = await f.notebook.save({ days: [{ date: '2026-01-06', changes: [{ ...ref('2026-01-06', target), title: target.title, remove: true }] }] });
  assert.equal(result.lineage.links.length, 0); assert.equal(personal(result).title, '共享事项');
  assert.equal(result.days.find(day => day.date === '2026-01-05').rows.length, 2);
});
test('metadata stripping fails readback after one attempt; malformed and duplicate metadata block without write', async () => {
  const f = fixture(original, text => text.replace(/<!-- xiaomi-note-state:[^]*?-->/u, ''));
  await assert.rejects(bind(f), { status: 409 }); assert.equal(f.writes(), 1);
  for (const content of [original + '\n<!-- xiaomi-note-state:broken -->', original + '\n<!-- xiaomi-note-state:broken',
      original + '\n<!-- xiaomi-note-state:e30= --><!-- xiaomi-note-state:e30= -->']) {
    const g = fixture(content); await assert.rejects(g.notebook.load(), { status: 409 }); assert.equal(g.writes(), 0);
  }
});
test('cloud-backed view order survives a separate notebook instance and rejects stale snapshot', async () => {
  const f = fixture(); const old = await f.notebook.load();
  await f.notebook.save({ lineageBefore: old.lineage, followupOrder: ['独立新增', '共享事项'] });
  assert.deepEqual((await f.notebook.load()).lineage.order, ['独立新增', '共享事项']);
  const second = fixture(f.content()); assert.deepEqual((await second.notebook.load()).lineage.order, ['独立新增', '共享事项']);
  await assert.rejects(f.notebook.save({ lineageBefore: old.lineage, followupOrder: ['共享事项'] }), { status: 409 });
});



test('linked move is rejected without creating a second ongoing task', async () => {
  const f = fixture(); let v = await bind(f);
  v = await f.notebook.save(action(v, dated(v), false));
  const target = dated(v), before = f.writes();
  await assert.rejects(f.notebook.save({ days: [{ date: '2026-01-06', changes: [{ ...ref('2026-01-06', target), title: target.title, moveToPersonal: true }] }] }), { status: 409 });
  assert.equal(f.writes(), before); assert.equal((await f.notebook.load()).lineage.links.length, 1);
});
test('binding duplicate identity or conflicting date does not change content', async () => {
  const f = fixture(original.replace(row('共享事项', true), row('共享事项', true) + '\r\n' + row('共享事项')));
  await assert.rejects(bind(f), { status: 409 }); assert.equal(f.writes(), 0); assert.ok(!f.content().includes('<!--'));
});
test('unknown metadata version is rejected and unrelated save preserves orphan linkage evidence', async () => {
  const f = fixture(); const linked = await bind(f);
  f.external(text => text.replace(' />独立新增', ' />独立新增保持'));
  const current = await f.notebook.load();
  // External rename of a linked source leaves the graph intact and inspectable, not silently migrated.
  f.external(text => text.replace(' />共享事项\r\n' + row('独立新增保持'), ' />外部来源\r\n' + row('独立新增保持')));
  const fresh = await f.notebook.load();
  await f.notebook.save({ lineageBefore: fresh.lineage, followupOrder: ['独立新增保持'] });
  assert.deepEqual((await f.notebook.load()).lineage.links, linked.lineage.links);
  const g = fixture(original + '\n<!-- xiaomi-note-state:' + Buffer.from(JSON.stringify({ version: 2, links: [], order: [] })).toString('base64') + ' -->');
  await assert.rejects(g.notebook.load(), { status: 409 }); assert.equal(g.writes(), 0);
});
test('HTTP exposes malformed metadata as an explicit conflict and keeps requests bounded', async t => {
  const { once } = await import('node:events'); const { startPage } = await import('./server.mjs');
  const f = fixture(original + '\n<!-- xiaomi-note-state:bad -->');
  const server = startPage({ notebook: f.notebook, port: 0 }); t.after(() => server.close()); await once(server, 'listening');
  const response = await fetch('http://127.0.0.1:' + server.address().port + '/api/todos', { headers: { 'X-Local-Todo': '1' } });
  assert.equal(response.status, 409); assert.match((await response.json()).error, /关联元数据/u); assert.equal(f.writes(), 0);
});

test('metadata removed by another client cannot turn a previously linked checkbox into a silent independent edit', async () => {
  const f = fixture(); const view = await bind(f), before = f.writes();
  f.external(text => text.replace(/<!-- xiaomi-note-state:[^]*?-->/u, ''));
  await assert.rejects(f.notebook.save(action(view, dated(view), false)), { status: 409 });
  assert.equal(f.writes(), before);
});
