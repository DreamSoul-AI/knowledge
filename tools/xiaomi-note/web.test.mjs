import assert from 'node:assert/strict';
import { once } from 'node:events';
import { test } from 'node:test';
import { xmlToMarkdown } from './node_modules/micloud-cli/dist/note/converter.js';
import { createNotebook } from './note.mjs';
import { createQuickNotes } from './quick-notes.mjs';
import { startPage } from './server.mjs';

function fixture(content) {
  let current = { content, setting: { themeId: 0 } };
  let writes = 0;
  return {
    read: async () => structuredClone(current),
    preserved: note => note.setting,
    async write(note, nextContent) {
      assert.deepEqual(note, current);
      current = { ...note, content: nextContent };
      writes++;
    },
    get writes() { return writes; },
    get content() { return current.content; },
  };
}

test('local UI endpoints update separate notes and reject stale or cross-origin writes', async t => {
  const schedule = fixture([
    '<text>01/05/2026</text>',
    '<input type="checkbox" indent="0" level="3" />整理书架',
    '<text>要保留的普通文字</text>',
    '<text>01/06/2026</text>',
    '<input type="checkbox" indent="0" level="3" />检查日历',
    '<text>月度尾部的随笔</text>',
  ].join('\n'));
  const quick = fixture('<text><b>原始正文</b></text>\n<text>原始第二行</text>');
  const notebook = createNotebook({ cloud: schedule, title: '示例日程', month: '2026-01', xmlToMarkdown });
  const quickNotes = createQuickNotes({ cloud: quick, xmlToMarkdown, now: () => new Date('2026-01-06T02:00:00Z') });
  const server = startPage({ notebook, quickNotes, port: 0 });
  t.after(() => server.close());
  await once(server, 'listening');

  const origin = 'http://127.0.0.1:' + server.address().port;
  const headers = { 'X-Local-Todo': '1' };
  const read = async path => {
    const response = await fetch(origin + path, { headers });
    assert.equal(response.status, 200);
    return response.json();
  };
  const write = (path, body, source = origin) => fetch(origin + path, {
    method: 'POST', headers: { ...headers, Origin: source, 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  const [page, todos, old] = await Promise.all([
    fetch(origin + '/?view=quick-notes').then(response => response.text()),
    read('/api/todos'),
    read('/api/quick-notes'),
  ]);
  assert.match(page, /id="quick-text"/u);
  assert.match(page, /id="personal-heading"/u);
  assert.doesNotMatch(page, /id="work-heading"|id="work-candidates"/u);
  assert.doesNotMatch(page, /__CHAT_LINK__/u);
  assert.equal((await fetch(origin + '/api/todos')).status, 403);
  const [today, previous] = todos.days;
  const checked = today.rows[0];
  const removed = previous.rows[0];
  const batch = { days: [
    { date: today.date, changes: [{ key: checked.key, title: checked.title, before: false, checked: true }] },
    { date: previous.date, changes: [{ key: removed.key, title: removed.title, before: false, remove: true }] },
  ] };
  assert.equal((await write('/api/todos', batch, 'https://example.com')).status, 403);
  assert.equal(schedule.writes, 0);

  const edited = await write('/api/quick-notes', { text: '原始正文\n修改为 <新内容>', revision: old.revision, mode: 'replace' });
  assert.equal(edited.status, 200);
  const newQuick = await edited.json();
  assert.equal(newQuick.text, '原始正文\n修改为 <新内容>');
  assert.match(quick.content, /^<text><b>原始正文<\/b><\/text>/u);
  assert.equal((await write('/api/quick-notes', { text: '旧草稿', revision: old.revision })).status, 409);
  assert.equal(schedule.writes, 0);

  const appended = await write('/api/quick-notes', { text: '一条新记录', revision: newQuick.revision });
  assert.match((await appended.json()).text, /2026-01-06 10:00\n一条新记录/u);
  assert.equal(quick.writes, 2);
  const updated = await write('/api/todos', batch);
  assert.equal(updated.status, 200);
  assert.equal((await updated.json()).outcome, 'verified');
  assert.equal(schedule.writes, 1);
  assert.match(schedule.content, /要保留的普通文字/u);
  assert.match(schedule.content, /checked="true" \/>检查日历/u);
  assert.doesNotMatch(schedule.content, /整理书架/u);
  assert.equal(quick.writes, 2);

  const additions = { days: [
    { date: '2026-01-08', changes: [{ title: '后一日的待办', add: true, checked: false }] },
    { date: '2026-01-07', changes: [{ title: '明天买菜 & <清单>', add: true, checked: false }] },
    { date: '2026-01-05', changes: [{ title: '补充一项', add: true, checked: true }] },
  ] };
  assert.equal((await write('/api/todos', {
    days: [{ date: '2026-01-32', changes: additions.days[0].changes }],
  })).status, 400);
  const newItems = await write('/api/todos', additions);
  assert.equal(newItems.status, 200);
  const receipt = await newItems.json();
  assert.equal(receipt.outcome, 'verified');
  assert.deepEqual(receipt.days.map(day => day.date), ['2026-01-08', '2026-01-07', '2026-01-06', '2026-01-05']);
  assert.equal(receipt.days[1].rows[0].title, '明天买菜 & <清单>');
  assert.equal(receipt.days[3].rows[0].checked, true);
  assert.match(schedule.content, /<text>01\/07\/2026<\/text>\n<input[^\n]+ \/>明天买菜 &amp; &lt;清单&gt;\n<text>01\/08\/2026<\/text>/u);
  assert.ok(schedule.content.endsWith('<text>月度尾部的随笔</text>'));
  assert.equal((await (await write('/api/todos', additions)).json()).outcome, 'already-current');
  assert.equal(schedule.writes, 2);
  assert.equal(quick.writes, 2);
});

test('reordering and renaming preserve records and reject concurrent list changes', async () => {
  const cloud = fixture([
    '<text>01/05/2026</text>',
    '<input type="checkbox" checked="true" />Email',
    '<text>保留手写</text>',
    '<input type="checkbox" />开会',
    '<text>尾部备注</text>',
  ].join('\r\n'));
  const notebook = createNotebook({ cloud, title: '示例日程', month: '2026-01', xmlToMarkdown });
  const original = (await notebook.load()).days[0];
  const order = { date: original.date, before: original.rows.map(row => row.key), titles: ['开会', 'Email'] };
  const reordered = await notebook.save({ orders: [order] });
  assert.deepEqual(reordered.days[0].rows.map(row => row.title), order.titles);
  assert.equal(reordered.days[0].rows[1].checked, true);
  assert.match(cloud.content, /\r\n<text>保留手写<\/text>\r\n/u);
  assert.ok(cloud.content.endsWith('<text>尾部备注</text>'));
  assert.equal((await notebook.save({ orders: [order] })).outcome, 'already-current');
  assert.equal(cloud.writes, 1);

  const email = reordered.days[0].rows[1];
  const renamed = await notebook.save({ days: [{ date: original.date, changes: [
    { key: email.key, title: email.title, before: true, renameTo: 'Email & <资料>' },
  ] }] });
  assert.equal(renamed.days[0].rows[1].title, 'Email & <资料>');
  assert.equal(renamed.days[0].rows[1].checked, true);
  const current = renamed.days[0].rows[1];
  await assert.rejects(notebook.save({ days: [{ date: original.date, changes: [
    { key: current.key, title: current.title, before: true, renameTo: '开会' },
  ] }] }), { status: 409 });
  await assert.rejects(notebook.save({ orders: [order] }), { status: 409 });
  assert.equal(cloud.writes, 2);
});

test('personal tasks preserve existing days and legacy work sections', async () => {
  const oldWork = '<text>工作待办（持续）</text>\n<input type="checkbox" />原有工作项\n<text>原文</text>';
  const original = '<text>01/05/2026</text>\n<input type="checkbox" />旧日期事项\n' + oldWork;
  const cloud = fixture(original);
  const notebook = createNotebook({ cloud, title: '示例日程', month: '2026-01', xmlToMarkdown });
  const add = title => ({ title, add: true, checked: false });
  const before = await notebook.load();
  assert.equal(Object.hasOwn(before, 'workCandidates'), false);
  assert.deepEqual(before.ongoing.map(list => list.date), ['personal']);
  assert.deepEqual(before.days[0].rows.map(row => row.title), ['旧日期事项']);
  assert.equal(cloud.writes, 0);
  await assert.rejects(notebook.save({ ongoing: [{ date: 'work', changes: [add('过期候选')] }] }), { status: 400 });
  assert.equal(cloud.writes, 0);
  const selection = { ongoing: [{ date: 'personal', changes: [add('交房租（20 日前）')] }] };
  const saved = await notebook.save(selection);
  assert.equal(saved.outcome, 'verified');
  assert.equal(cloud.writes, 1);
  assert.ok(cloud.content.endsWith(original));
  assert.deepEqual(saved.days, before.days);
  assert.equal((await notebook.save(selection)).outcome, 'already-current');
  const [personalRow] = saved.ongoing[0].rows;
  const done = await notebook.save({ ongoing: [{ date: 'personal', changes: [
    { key: personalRow.key, title: personalRow.title, before: false, checked: true },
  ] }], days: [{ date: '2026-01-08', changes: [add('周四独有事项')] }] });
  assert.equal(done.ongoing[0].rows[0].checked, true);
  assert.equal(done.ongoing[0].rows.length, 1);
  assert.deepEqual(done.days[0].rows.map(row => row.title), ['周四独有事项']);
  assert.deepEqual(done.days[1], before.days[0]);
  assert.ok(cloud.content.endsWith(oldWork));
  const old = done.days[1].rows[0];
  const move = { days: [{ date: done.days[1].date, changes: [
    { key: old.key, title: old.title, before: false, moveToPersonal: true },
  ] }] };
  const moved = await notebook.save(move);
  assert.equal(moved.days[1].rows.length, 0);
  assert.equal(moved.ongoing[0].rows[1].title, old.title);
  assert.equal(cloud.content.split(old.title).length, 2);
  assert.equal((await notebook.save(move)).outcome, 'already-current');
  assert.ok(cloud.content.endsWith(oldWork));
});

test('attributed ongoing headings retain section boundaries, editable rows and original formatting', async () => {
  const work = '<text indent="1">工作待办（持续）</text>\r\n<input type="checkbox" indent="1" level="3" />原有工作项';
  const content = [
    '<text indent="1">01/01/2027</text>',
    '<input type="checkbox" indent="1" level="3" />当天事项',
    work,
    '<text indent="1">个人待办（持续）</text>',
    '<input type="checkbox" indent="1" level="3" />办公用具',
    '<text indent="1">01/02/2027</text>',
    '<input type="checkbox" indent="1" level="3" />Email',
  ].join('\r\n');
  const cloud = fixture(content);
  const notebook = createNotebook({ cloud, month: '2027-01', title: '示例日程', xmlToMarkdown });
  const before = await notebook.load();
  assert.deepEqual(before.days.find(day => day.date === '2027-01-01').rows.map(row => row.title), ['当天事项']);
  assert.equal(before.ongoing[0].rows[0].title, '办公用具');
  assert.equal(cloud.content, content);
  assert.equal(cloud.writes, 0);
  const source = before.ongoing[0].rows[0];
  const saved = await notebook.save({ ongoing: [{ date: 'personal', changes: [
    { key: source.key, title: source.title, before: false, checked: true },
  ] }] });
  assert.equal(saved.ongoing[0].rows[0].checked, true);
  assert.deepEqual(saved.days, before.days);
  assert.equal(cloud.content, content.replace(' />办公用具', ' checked="true" />办公用具'));
  assert.equal(cloud.writes, 1);
});
