import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { test } from 'node:test';
const source = readFileSync(new URL('./app.js', import.meta.url), 'utf8');
function fill({ accept = true, duplicated = false } = {}) {
  const snapshots = { days: [{ date: '2026-01-06', rows: [{ key: 'd', title: '已有', checked: true, editable: !duplicated }] }],
    ongoing: [{ date: 'personal', rows: [{ key: 's', title: '已有', checked: false, editable: true }, { key: 'n', title: '新持续', checked: false, editable: true }] }] };
  const messages = [], prompts = [], drafts = new Map();
  const context = vm.createContext({ snapshot: snapshots, activeDate: '2026-01-06', drafts, bindingDrafts: [],
    element: () => ({ disabled: false }), currentList: date => date === 'personal' ? snapshots.ongoing[0] : snapshots.days[0],
    displayedRows: (list, changes) => [...(list?.rows ?? []), ...[...(changes?.values() ?? [])].filter(change => change.add)],
    status: message => messages.push(message), updateDrafts: (date, changes) => drafts.set(date, changes),
    window: { confirm: text => { prompts.push(text); return accept; } },
  });
  vm.runInContext(source.slice(source.indexOf('function stageFollowupsForSelectedDate()'), source.indexOf('function restoreMoveSource(')), context);
  return { context, drafts, prompts, messages, run: () => vm.runInContext('stageFollowupsForSelectedDate()', context) };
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
