const mockJournal = require('./mock_journal.js');
const test = require('node:test');
const assert = require('node:assert/strict');
const {inspectTargets, dispatchBatch, localJournal, dispatchExplicitCodeMode} = require('../../scripts/agent_coordinator.js');
const patrol = require('../../scripts/patrol_batch.js');
const reply = value => ({content:[{type:'text',text:JSON.stringify(value)}]});
const host = (id, stamp=1, state='idle') => ({id,kind:'codex',hostId:'local',updatedAt:stamp,status:{type:state}});
const msg = id => ({id,type:'agentMessage',phase:'final_answer',text:id});
const page = (id,stamp,items,extra={}) => ({thread:host(id,stamp),page:{order:'newest_first'},turns:[{id:'turn',items,...extra}]});
function plan(rows) {
 const context={schema:'dashboard-agent-context/v1',source:'explicit-targets',round_id:'round',selection_revision:0,conversations:rows.map(r=>({updated_at:1,...r}))};
 const assignments=rows.map(r=>({target_key:r.target_key,task_key:r.target_key.split(':')[1],stage_id:'stage',prompt:'Synthetic authorized work'}));
 const batch={schema:'dashboard-agent-dispatch/v1',round_id:'round',selection_revision:0,batch_id:'batch',assignments,
 authorization:{user_approved:true,source_message_ref:'synthetic current user turn',quote:'Synthetic approval of isolated tests',approved_targets:rows.map(r=>r.target_key)}};
 return {context,batch};
}
test('F1 excluded and skipped remain excluded through the context projection',()=>{
 const c=patrol.coordinatorContext({groups:{skipped:[{key:'local:excluded',selected:false,result:'skipped',status:'idle'}]},round_id:'round',selection_revision:0});
 assert.equal(c.conversations[0].selected,false);
 const {batch}=plan(c.conversations);
 assert.throws(()=>require('../../scripts/agent_coordinator.js').validateBatch(c,batch),/已勾选/);
});
test('F2 projected freshness survives runPatrol and blocks a newer live thread',async()=>{
 const snapshot={revision:1,selection_revision:0,selected:[{key:'local:work'}],choices:{'local:work':{selected:true}},sections:[]};
 const result=await patrol.runPatrol({native:{list:async()=>reply({sections:[{sectionId:'pinned',itemKeys:['codex:thread:local:work']}],pinnedThreads:[host('work',1)],threads:[]}),read:async args=>reply(args.includeTurns===false?{thread:host('work',1)}:page('work',1,[msg('item')]))},local:async action=>action==='finish'?{revision:2}:snapshot});
 const c=patrol.coordinatorContext(result);
 assert.equal(c.conversations[0].updated_at,1);
 const {context,batch}=plan(c.conversations);
 const outcome=await dispatchBatch({mcp__codex_app__read_thread:async()=>reply(page('work',2,[msg('new')]))},context,batch);
 assert.equal(outcome.assignments[0].status,'stale_context');
});
test('F3 stale pending cursor can reappear in a fresh version without false duplicate detection',async()=>{
 const updates=[];
 const row={key:'local:work',checkpoint:{stamp:1,anchor:{turn:'turn',item:'old'},pending:{stamp:2,itemCursor:'same-page',itemTurn:'turn',snippets:{},head:{turn:'turn',item:'obsolete'},new_items:1}}};
 const snapshot={revision:1,selection_revision:0,selected:[row],choices:{'local:work':{selected:true}},sections:[]};
 const result=await patrol.runPatrol({native:{list:async()=>reply({sections:[{sectionId:'pinned',itemKeys:['codex:thread:local:work']}],pinnedThreads:[host('work',3)],threads:[]}),read:async args=>reply(args.includeTurns===false?{thread:host('work',3)}:args.itemCursor?{threadId:'work',turnId:'turn',items:[msg('old')]}:page('work',3,[msg('new')],{nextItemCursor:'same-page'}))},local:async action=>action==='finish'?{revision:2}:snapshot,onUpdate:r=>updates.push(r.result)});
 assert.equal(result.groups.changed[0].complete,true);
 assert.equal(updates.at(-1),'changed');
});
test('F4 lost anchor retains trusted checkpoint and retries bodies on the next round',async()=>{
 let stamp=1,bodies=0;
 const tools={mcp__codex_app__read_thread:async args=>{if(args.includeTurns===false)return reply({thread:host('lost',stamp)});bodies++;return reply(page('lost',stamp,[msg(stamp===1?'old':'new')]));}};
 const targets=[{hostId:'local',threadId:'lost'}];
 const first=await inspectTargets(tools,targets);stamp=2;
 const second=await inspectTargets(tools,targets,{previous:first});
 assert.equal(second.conversations[0].checkpoint.pending,null);
 assert.equal(second.conversations[0].updated_at,1);
 bodies=0;const third=await inspectTargets(tools,targets,{previous:second});
 assert.equal(bodies,1);assert.equal(third.conversations[0].complete,false);
 assert.deepEqual(third.conversations[0].checkpoint.anchor,first.conversations[0].checkpoint.anchor);
});
test('F5 unread gap blocks only its target and never claims or sends to it',async()=>{
 const {context,batch}=plan([{target_key:'local:gap',selected:true,status:'idle',complete:false,result:'gap'},{target_key:'local:good',selected:true,status:'idle',complete:true}]);
 const sent=[],claimed=[];
 const result=await dispatchBatch({mcp__codex_app__read_thread:async args=>reply(page(args.threadId,1,[])),mcp__codex_app__send_message_to_thread:async args=>{sent.push(args.threadId);return reply({accepted:true});}},context,batch,{mode:'send',journal:{claim:async items=>{claimed.push(items[0].target_key);return {items:[{marker:items[0].marker,claimed:true}]};},finish:async()=>({})}});
 assert.deepEqual(sent,['good']);assert.deepEqual(claimed,['local:good']);
 assert.equal(result.assignments[0].status,'blocked');assert.equal(result.assignments[1].status,'accepted_by_tool');
});
test('F6 absent receipt and turn IDs cannot confirm delivery or start',async()=>{
 const {context,batch}=plan([{target_key:'local:work',selected:true,status:'idle'}]);
 const result=await dispatchBatch({mcp__codex_app__read_thread:async()=>reply({thread:host('work'),turns:[{items:[msg('old')]}]}),mcp__codex_app__send_message_to_thread:async()=>reply({accepted:true})},context,batch,{mode:'send',journal:mockJournal()});
 assert.equal(result.assignments[0].status,'accepted_by_tool');assert.equal(result.assignments[0].delivery_status,'unconfirmed');
 assert.equal(result.assignments[0].observed_turn_id,undefined);
});
test('F7 scope_changed stays structured and requires a fresh round',async()=>{
 const tools={apply_patch:async()=>({}),exec_command:async({cmd})=>({exit_code:0,output:JSON.stringify(cmd.includes(' census ')?{revision:1,selection_revision:0,selected:[{key:'local:work'}],choices:{'local:work':{selected:true}}}:{revision:2})}),mcp__codex_app__list_threads:async()=>reply({sections:[{sectionId:'pinned',itemKeys:['codex:thread:local:work']}],pinnedThreads:[host('work')],threads:[]}),mcp__codex_app__read_thread:async()=>reply({thread:host('work')})};
 const result=await patrol.runCodeMode(tools,{repo:'X:/mock',scope:'X:/mock/scope.json',python:'python',ledger:'X:/mock/ledger.md'});
 assert.equal(result.result,'scope_changed');assert.equal(result.retry,true);
});
test('F8 changed body version fails closed without advancing the trusted anchor or pending',async()=>{
 const checkpoint={stamp:1,anchor:{turn:'turn',item:'old'}};
 const result=await patrol.changes({key:'local:work',checkpoint},{updatedAt:2},async()=>page('work',3,[msg('old'),msg('new')]));
 assert.equal(result.complete,false);assert.equal(result.result,'unknown');
 assert.equal(result.checkpoint.stamp,1);assert.deepEqual(result.checkpoint.anchor,checkpoint.anchor);assert.equal(result.checkpoint.pending,null);
});
test('F8 continuation pages with a different version are rejected',async()=>{
 const checkpoint={stamp:1,anchor:{turn:'old-turn',item:'old'},pending:{stamp:2,turnCursor:'next',head:{turn:'new-turn',item:'new'},snippets:{},new_items:1}};
 const result=await patrol.changes({key:'local:work',checkpoint},{updatedAt:2},async()=>page('work',3,[msg('old')]));
 assert.equal(result.complete,false);assert.equal(result.checkpoint.pending,null);
});
test('F8 unversioned item pages require a matching final metadata version',async()=>{
 const checkpoint={stamp:1,anchor:{turn:'turn',item:'old'}};
 let checks=0;
 const result=await patrol.changes({key:'local:work',checkpoint},{updatedAt:2},async args=>{
   if(args.includeTurns===false){checks++;return {thread:host('work',3)};}
   return args.itemCursor?{threadId:'work',turnId:'turn',items:[msg('old')]}:page('work',2,[msg('new')],{nextItemCursor:'older'});
 });
 assert.equal(checks,1);assert.equal(result.complete,false);assert.equal(result.checkpoint.stamp,1);assert.equal(result.checkpoint.pending,null);
});
test('F8 explicit reader never promotes an unversioned mixed-page anchor',async()=>{
 let stamp=1,checks=0;
 const tools={mcp__codex_app__read_thread:async args=>{
  if(args.includeTurns===false){checks++;return reply({thread:host('work',checks>1?3:stamp)});}
  if(stamp===1)return reply(page('work',1,[msg('old')]));
  return reply(args.itemCursor?{threadId:'work',turnId:'turn',items:[msg('old')]}:page('work',2,[msg('new')],{nextItemCursor:'older'}));
 }};
 const targets=[{hostId:'local',threadId:'work'}];
 const first=await inspectTargets(tools,targets);stamp=2;
 const second=await inspectTargets(tools,targets,{previous:first});
 assert.equal(second.conversations[0].status,'unknown');assert.equal(second.conversations[0].complete,false);
 assert.deepEqual(second.conversations[0].checkpoint.anchor,first.conversations[0].checkpoint.anchor);
});
function transport({failCleanup='throw',failCommand=false}={}) {
 let commands=0;
 return {async exec_command({cmd}){if(cmd.startsWith('Test-Path'))return {exit_code:0,output:'True'};commands++;if(failCommand)return {exit_code:1,output:'primary command failure'};return {exit_code:0,output:JSON.stringify(cmd.includes(' claim ')?{items:[{marker:'[dashboard-task:work|stage:stage]',claimed:true}]}:{updated:1})};},async apply_patch(patch){if(patch.includes('Delete File')){if(failCleanup==='throw')throw new Error('cleanup synthetic failure');return {isError:true};}return {};},get commands(){return commands;}};
}
for(const kind of ['throw','isError'])test(`F9 ${kind} cleanup cannot mask successful claim/finish`,async()=>{
 const tools=transport({failCleanup:kind});const journal=await localJournal(tools,{repo:'X:/mock',python:'python'});
 const result=await journal.claim([{marker:'[dashboard-task:work|stage:stage]'}]);
 assert.equal(result.items[0].claimed,true);assert.equal(result.cleanup_error.action,'claim');
 const finished=await journal.finish([]);assert.equal(finished.updated,1);assert.equal(finished.cleanup_error.action,'finish');
});
test('F9 primary command error survives simultaneous cleanup failure',async()=>{
 const journal=await localJournal(transport({failCommand:true}),{repo:'X:/mock',python:'python'});
 await assert.rejects(()=>journal.claim([]),error=>error.message==='primary command failure' && error.cleanup_error.action==='claim');
});
test('F9 successful claim cleanup error still sends once and retains both cleanup warnings',async()=>{
 const tools=transport();let sends=0;
 tools.mcp__codex_app__read_thread=async()=>reply(page('work',1,[]));
 tools.mcp__codex_app__send_message_to_thread=async()=>{sends++;return reply({accepted:true});};
 const {context,batch}=plan([{target_key:'local:work',selected:true,status:'idle'}]);
 const outcome=await dispatchExplicitCodeMode(tools,{repo:'X:/mock',python:'python',context,batch,mode:'send'});
 assert.equal(sends,1);assert.equal(outcome.assignments[0].status,'accepted_by_tool');assert.equal(outcome.assignments[0].cleanup_errors.length,2);
});
