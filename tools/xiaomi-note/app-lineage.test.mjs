import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { test } from 'node:test';
const source = readFileSync(new URL('./app.js', import.meta.url), 'utf8');
function fill({ accept = true, duplicated = false, snapshots = {
  days: [{ date: '2026-01-06', rows: [{ key: 'd', title: '已有', checked: true, editable: !duplicated }] }],
  ongoing: [{ date: 'personal', rows: [{ key: 's', title: '已有', checked: false, editable: true }, { key: 'n', title: '新持续', checked: false, editable: true }] }],
}, visibleTitles = ['已有', '新持续'] } = {}) {
  const messages = [], prompts = [], drafts = new Map(), handlers = {}, requests = [];
  const context = vm.createContext({ snapshot: snapshots, activeDate: '2026-01-06', drafts, bindingDrafts: [], orderDrafts: new Map(),
    element: id => id === 'personal-tasks' ? { children: visibleTitles.map(title => ({ dataset: { title } })) }
      : { disabled: false, addEventListener: (event, handler) => { handlers[id + ':' + event] = handler; } },
    currentList: date => date === 'personal' ? snapshots.ongoing[0] : snapshots.days.find(day => day.date === date),
    storeDrafts: () => {}, render: () => {},
    followupOrderDirty: false, synchronize: batch => requests.push(structuredClone(batch)),
    status: message => messages.push(message), updateDrafts: (date, changes) => drafts.set(date, changes),
    window: { confirm: text => { prompts.push(text); return accept; } },
  });
  vm.runInContext(source.slice(source.indexOf('function displayedRows('), source.indexOf('function uncheckedRows(')), context);
  vm.runInContext(source.slice(source.indexOf('function stageFollowupsForSelectedDate()'), source.indexOf('function restoreMoveSource(')), context);
  vm.runInContext(source.slice(source.indexOf("element('save').addEventListener"), source.indexOf("window.addEventListener('beforeunload'")), context);
  return { context, drafts, prompts, messages, requests, run: () => vm.runInContext('stageFollowupsForSelectedDate()', context), save: () => handlers['save:click']() };
}
test('actual fill function previews existing mismatched states and new copy; confirmation adds identity only', () => {
  const f = fill(); f.run();
  assert.equal(f.context.bindingDrafts.length, 2);
  const existing = f.context.bindingDrafts.find(binding => binding.source.key === 's');
  assert.equal(existing.source.before, false); assert.equal(existing.target.before, true);
  assert.ok(!f.drafts.get('2026-01-06').has('d'));
  assert.match(f.prompts[0], /确认表示同一事项/u); assert.match(f.prompts[0], /本次只保存关系，不改现有勾选/u);
  f.run(); assert.equal(f.context.bindingDrafts.length, 2);
});
test('declined binding never becomes identity; ambiguous existing title is excluded', () => {
  const declined = fill({ accept: false }); declined.run(); assert.equal(declined.context.bindingDrafts.length, 0);
  const ambiguous = fill({ duplicated: true }); ambiguous.run();
  assert.ok(!ambiguous.context.bindingDrafts.some(binding => binding.source.key === 's'));
  assert.ok(ambiguous.messages.some(text => text.includes('歧义')));
});
test('fill orders existing and new dated copies by the visible follow-up order without changing bindings or states', () => {
  const snapshots = {
    days: [{ date: '2026-01-06', rows: [
      { key: 'local', title: '当日独有', checked: false, editable: true },
      { key: 'd', title: '已有', checked: true, editable: true },
      { key: 'email', title: 'Email', checked: true, editable: true },
    ] }],
    ongoing: [{ date: 'personal', rows: [
      { key: 's', title: '已有', checked: false, editable: true },
      { key: 'n', title: '新持续', checked: false, editable: true },
    ] }],
  };
  const original = structuredClone(snapshots);
  const f = fill({ snapshots, visibleTitles: ['新持续', 'Email', '已有'] });
  f.run();
  const changes = f.drafts.get('2026-01-06');
  assert.deepEqual([...changes.values()].map(row => row.title), ['新持续', '开会', '家居用具']);
  assert.deepEqual([...f.context.orderDrafts.get('2026-01-06').before], ['local', 'd', 'email']);
  const ordered = () => [...vm.runInContext('displayedRows(currentList(activeDate), drafts.get(activeDate)).map(row => row.title)', f.context)];
  assert.deepEqual(ordered(), ['新持续', 'Email', '已有', '当日独有', '开会', '家居用具']);
  assert.equal(f.context.bindingDrafts.length, 2);
  assert.equal(f.context.bindingDrafts.find(binding => binding.source.key === 's').target.before, true);
  assert.deepEqual(snapshots, original);
  f.run();
  assert.equal(changes.size, 3);
  assert.equal(f.context.bindingDrafts.length, 2);
  assert.deepEqual(ordered(), ['新持续', 'Email', '已有', '当日独有', '开会', '家居用具']);
});
test('actual follow-up rendering shows each open daily routine once and retains completed ongoing entries', () => {
  const row = (key, title, checked = false) => ({ key, title, checked, editable: true });
  const day = { date: '2026-01-06', rows: [row('email', 'Email'), row('meeting', '开会'), row('other', '普通事项')] };
  const personal = { date: 'personal', rows: [row('p-email', 'Email'), row('home', '家居用具'), row('source', '独立来源'), row('done', '已完成', true)] };
  const original = structuredClone({ day, personal });
  const elements = new Map();
  const element = id => {
    if (!elements.has(id)) elements.set(id, { children: [], replaceChildren(...children) { this.children = children; }, querySelector: () => ({}) });
    return elements.get(id);
  };
  const context = vm.createContext({ snapshot: { days: [day] }, activeDate: day.date, drafts: new Map(), orderDrafts: new Map(),
    followupOrder: ['独立来源', 'Email', '普通事项', '开会', '家居用具'], element,
    currentDay: () => day, currentList: () => personal,
    renderTask: () => ({ dataset: {}, querySelector: () => null }),
  });
  vm.runInContext(source.slice(source.indexOf('function displayedRows('), source.indexOf('function uncheckedRows(')), context);
  vm.runInContext(source.slice(source.indexOf('function renderPersonalTasks()'), source.indexOf('function selectDay(')), context);
  vm.runInContext('renderPersonalTasks()', context);
  assert.deepEqual(elements.get('personal-tasks').children.map(item => item.dataset.title), ['独立来源', 'Email', '普通事项', '开会', '家居用具']);
  assert.equal(elements.get('followup-count').textContent, '5 项');
  assert.deepEqual(elements.get('personal-completed-tasks').children.map(item => item.dataset.title), ['已完成']);
  assert.deepEqual({ day, personal }, original);
});
test('fill and actual save serialize a new date in visible order while preserving existing drafts and explicit lineage', async () => {
  let content = '<text>01/05/2026</text>\n<input type="checkbox" />晚排\n<text>个人待办（持续）</text>\n<input type="checkbox" />早排\n<input type="checkbox" />中排';
  const notebook = createNotebook({ month: '2026-01', title: '示例日程', xmlToMarkdown,
    cloud: { read: async () => ({ content, setting: {} }), preserved: note => note.setting, write: async (_, next) => { content = next; } },
  });
  const snapshots = await notebook.load();
  const f = fill({ snapshots, visibleTitles: ['中排', '早排', '晚排'] });
  const key = 'add:暂存备注';
  f.drafts.set('2026-01-06', new Map([[key, { key, title: '暂存备注', add: true, checked: true }]]));
  f.run(); f.save();
  assert.equal(f.requests.length, 1);
  const batch = f.requests[0];
  assert.deepEqual(batch.orders[0].titles, ['中排', '早排', '晚排', '暂存备注', '开会', 'Email', '家居用具']);
  assert.equal(batch.bindings.length, 2);
  const saved = await notebook.save(batch);
  assert.deepEqual(saved.days[0].rows.map(row => row.title), batch.orders[0].titles);
  assert.equal(saved.days[0].rows.find(row => row.title === '暂存备注').checked, true);
  assert.deepEqual(saved.days[1], snapshots.days[0]);
  assert.equal(saved.lineage.links.length, 2);
  assert.deepEqual(saved.ongoing[0].rows.map(row => row.checked), [false, false]);
});
test('actual synchronize failure preserves checkbox, binding and sorting drafts', async () => {
  const drafts = new Map([['2026-01-06', new Map([['d', { checked: true }]])]]), bindings = [{ source: { key: 's' } }];
  const context = vm.createContext({ drafts, bindingDrafts: bindings, orderDrafts: new Map(), followupOrderDirty: true,
    snapshot: { days: [] }, busy: false, requiresRefresh: false, request: async () => { throw new Error('synthetic readback conflict'); },
    status: () => {}, updateControls: () => {}, storeDrafts: () => { throw new Error('must not clear on failure'); },
  });
  const start = source.indexOf('async function synchronize(batch)');
  const end = source.indexOf("select.addEventListener", start);
  vm.runInContext(source.slice(start, end), context);
  await vm.runInContext('synchronize({ days: [] })', context);
  assert.equal(drafts.size, 1); assert.equal(context.bindingDrafts, bindings); assert.equal(context.followupOrderDirty, true);
  assert.equal(context.requiresRefresh, true);
});
import { createNotebook } from './note.mjs';
import { xmlToMarkdown } from './node_modules/micloud-cli/dist/note/converter.js';
async function moveFixture() {
  let content = '<text>01/06/2026</text>\n<input type="checkbox" indent="0" level="3" />来源A\n<input type="checkbox" indent="0" level="3" />未关联C\n<text>个人待办（持续）</text>\n<input type="checkbox" indent="0" level="3" />来源A', writes = 0;
  const cloud = { read: async () => ({content,setting:{themeId:1}}), preserved: note => note.setting,write: async (_,next) => {content=next;writes++;} };
  const notebook=createNotebook({cloud,month:'2026-01',title:'synthetic move',xmlToMarkdown});
  let view=await notebook.load();const s=view.ongoing[0].rows[0],d=view.days[0].rows[0];
  view=await notebook.save({lineageBefore:view.lineage,bindings:[{source:{date:'personal',key:s.key,before:false},target:{date:'2026-01-06',key:d.key,before:false}}]});
  view=await notebook.save({days:[{date:'2026-01-06',changes:[{key:d.key,title:d.title,before:false,renameTo:'副本B'}]}]});
  return {notebook,view,content:()=>content,writes:()=>writes};
}
function actualMoveUI(fixture, drafts=new Map()) {
  const handlers={},messages=[],requests=[],pending=[];
  const context=vm.createContext({snapshot:fixture.view,drafts,orderDrafts:new Map(),bindingDrafts:[],followupOrderDirty:false,
    element:id=>({get disabled(){return id==='save'&&!drafts.size;},addEventListener:(event,handler)=>{handlers[id+':'+event]=handler;},querySelector:()=>({open:false}),querySelectorAll:()=>[]}),
    currentList:date=>date==='personal'?fixture.view.ongoing[0]:fixture.view.days.find(day=>day.date===date),
    displayedRows:(list,changes)=>[...(list?.rows??[]),...[...(changes?.values()??[])].filter(change=>change.add)],
    status:message=>messages.push(message),storeDrafts:()=>{},render:()=>{},
    synchronize:batch=>{requests.push(structuredClone(batch));pending.push(fixture.notebook.save(JSON.parse(JSON.stringify(batch))));},
  });
  vm.runInContext(source.slice(source.includes('function isLinkedSource(') ? source.indexOf('function isLinkedSource(') : source.indexOf('function stagePersonalMove('),source.indexOf('function attachDrag(')),context);
  vm.runInContext(source.slice(source.indexOf("element('save').addEventListener"),source.indexOf("window.addEventListener('beforeunload'")),context);
  return {handlers,messages,requests,pending,drafts,move:row=>vm.runInContext(`stagePersonalMove(${JSON.stringify({date:'2026-01-06',key:row.key})})`,context)};
}
test('actual linked renamed row drag -> actual save mapping sends no remove/add and preserves relation/states',async()=>{
 const f=await moveFixture(),row=f.view.days[0].rows.find(row=>row.title==='副本B'),before=f.content(),writes=f.writes(),ui=actualMoveUI(f);
 ui.move(row);ui.handlers['save:click']();assert.equal(ui.drafts.size,0);assert.equal(ui.requests.length,0);assert.equal(f.content(),before);assert.equal(f.writes(),writes);
 assert.ok(ui.messages.some(text=>text.includes('已关联持续来源')));assert.equal((await f.notebook.load()).lineage.links.length,1);
});
test('actual linked move rejects before touching an existing rename draft',async()=>{
 const f=await moveFixture(),row=f.view.days[0].rows.find(row=>row.title==='副本B');
 const drafts=new Map([['2026-01-06',new Map([[row.key,{key:row.key,title:row.title,before:false,renameTo:'尚未保存D'}]])]]),before=structuredClone(drafts),ui=actualMoveUI(f,drafts);
 ui.move(row);assert.deepEqual(drafts,before);assert.equal(ui.requests.length,0);
});
test('actual save mapping rejects restored old remove/add transfer drafts after source was linked',async()=>{
 const f=await moveFixture(),row=f.view.days[0].rows.find(row=>row.title==='副本B'),key='add:'+row.title;
 const drafts=new Map([['2026-01-06',new Map([[row.key,{key:row.key,title:row.title,before:false,remove:true,moveKey:key}]])],['personal',new Map([[key,{key,title:row.title,add:true,checked:false,sourceDate:'2026-01-06',sourceKey:row.key}]])]]);
 const original=structuredClone(drafts),content=f.content(),writes=f.writes(),ui=actualMoveUI(f,drafts);ui.handlers['save:click']();
 assert.equal(ui.requests.length,0);assert.deepEqual(drafts,original);assert.equal(f.content(),content);assert.equal(f.writes(),writes);assert.ok(ui.messages.some(text=>text.includes('未提交')));
});
test('unlinked actual drag -> actual save mapping still transfers once through notebook.save',async()=>{
 const f=await moveFixture(),row=f.view.days[0].rows.find(row=>row.title==='未关联C'),ui=actualMoveUI(f);ui.move(row);ui.handlers['save:click']();assert.equal(ui.requests.length,1);await Promise.all(ui.pending);
 const view=await f.notebook.load();assert.ok(!view.days[0].rows.some(item=>item.title==='未关联C'));assert.equal(view.ongoing[0].rows.filter(item=>item.title==='未关联C').length,1);
 assert.equal(view.ongoing[0].rows.find(item=>item.title==='未关联C').checked,false);assert.equal(view.lineage.links.length,1);
});
