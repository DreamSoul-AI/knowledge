import assert from 'node:assert/strict';
import { test } from 'node:test';
import { prepareWithOngoing } from './selective-adapter.mjs';
import { inspectSchedule } from './note.mjs';
import { readState } from './lineage.mjs';
import { xmlToMarkdown } from './node_modules/micloud-cli/dist/note/converter.js';
const row = (title, checked = false) => '<input type="checkbox" indent="1" level="3"' + (checked ? ' checked="true"' : '') + ' />' + title;
const body = ['<text>01/05/2026</text>', row('历史未选'), '<text>01/06/2026</text>', row('开会', true),
  '<text>个人待办（持续）</text>', row('独立来源'), row('已完成来源', true), '<text>工作待办（持续）</text>', row('旧工作原文')].join('\n');
const input = { today:'01/06/2026',items:[{kind:'work',title:'分流',key:'route',evidence:'synthetic'}, {kind:'meeting',title:'开会',key:'routine',evidence:'synthetic'}],complete:[] };
function callback(capture, additions = false) {
  // A selected-executor boundary stub: legacy executor behavior itself is tested through its real isolated daily entry.
  return (content, request) => {
    capture.push(structuredClone(request)); const selected = request.items.filter(item => item.key.startsWith('ongoing:'));
    return { body: additions ? content.replace('<text>个人待办（持续）</text>', selected.map(item => row(item.title)).join('\n') + '\n<text>个人待办（持续）</text>') : content,
      added: additions ? selected.map(item => item.title) : [],completed:[],routed:request.items.filter(item=>item.kind==='work'),record:{keys:request.items.map(item=>item.key),titles:[]} };
  };
}
test('selective adapter scans all independent rows, default chooses none and preserves old plan fields', () => {
  const calls=[]; const before=structuredClone(input);
  const result=prepareWithOngoing({ content:body,input,prepare:callback(calls),xmlToMarkdown });
  assert.deepEqual(input,before); assert.deepEqual(calls[0],input); assert.equal(result.ongoingSources.length,2);
  assert.deepEqual(result.ongoingSources.map(row=>row.checked),[false,true]); assert.equal(result.body,body);
});
test('configured auto policy selects unfinished independent source only and persists new explicit lineage', () => {
  const calls=[];const result=prepareWithOngoing({content:body,input,prepare:callback(calls,true),xmlToMarkdown,autoOngoing:true});
  const selected=calls[0].items.filter(item=>item.key.startsWith('ongoing:'));
  assert.deepEqual(selected.map(item=>item.title),['独立来源']);assert.equal(result.routed[0].title,'分流');
  const state=readState(result.body);assert.equal(state.links.length,1);assert.deepEqual(state.links[0].refs.map(ref=>ref.date),['personal','2026-01-06']);
  assert.ok(result.body.includes(row('开会',true)));assert.ok(result.body.includes('<text>工作待办（持续）</text>\n'+row('旧工作原文')));
  assert.ok(result.record.keys.includes('ongoing:'+state.links[0].id));
});
test('malformed, stale, duplicate or ambiguous source selection fails before invoking selected executor', () => {
  const source=inspectSchedule(body,'2026-01',xmlToMarkdown).sections.get('personal')[0][0];
  for (const ongoingSelections of [[{key:source.key,before:true}],[{key:'unknown',before:false}],[{key:source.key,before:false},{key:source.key,before:false}],false]) {
    const calls=[];assert.throws(()=>prepareWithOngoing({content:body,input:{...input,ongoingSelections},prepare:callback(calls),xmlToMarkdown}));assert.equal(calls.length,0);
  }
  const calls=[];assert.throws(()=>prepareWithOngoing({content:body.replace(row('独立来源'),row('独立来源')+'\n'+row('独立来源')),input,prepare:callback(calls),xmlToMarkdown,autoOngoing:true}));assert.equal(calls.length,0);
});
test('same text in explicit plan is not silently assigned independent identity', () => {
  const calls=[];assert.throws(()=>prepareWithOngoing({content:body,input:{...input,items:[...input.items,{kind:'personal',title:'独立来源',key:'different-origin',evidence:'synthetic'}]},prepare:callback(calls),xmlToMarkdown,autoOngoing:true}),/身份未确认/u);assert.equal(calls.length,0);
});
test('existing copy produces confirmation candidate without resetting its completion', () => {
  const calls=[];const existing=body.replace(row('开会',true),row('开会',true)+'\n'+row('独立来源',true));
  const result=prepareWithOngoing({content:existing,input,prepare:callback(calls),xmlToMarkdown,autoOngoing:true});
  assert.equal(result.bindingCandidates.length,1);assert.equal(result.bindingCandidates[0].source.before,false);assert.equal(result.bindingCandidates[0].target.before,true);
  assert.equal(result.body,existing);assert.equal(readState(result.body).links.length,0);
});
