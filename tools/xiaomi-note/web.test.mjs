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
