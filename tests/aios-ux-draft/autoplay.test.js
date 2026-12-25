const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const code = fs.readFileSync(path.join(__dirname, "../../skills/product/aios-ux-draft/scripts/autoplay.js"),"utf8");

async function fixture() {
  const page = {type:"PAGE",id:"1:1",flowStartingPoints:[{nodeId:"1:2",name:"Original"}]};
  const nodes = {};
  const section = nodes["2:0"] = {type:"SECTION",visible:true,id:"2:0",parent:page,name:"X01 · 自动播放 · V1"};
  const sources = ["1:2","1:3","1:4"], copies = ["2:1","2:2","2:3"];
  for (const id of [...sources,...copies]) {
    const edges = sources.includes(id) ? [{trigger:{type:"ON_CLICK"},actions:[]}] : [];
    nodes[id] = {type:"FRAME",id,visible:true,parent:sources.includes(id) ? page : section,
      width:100,height:80,findAll:()=>[],edges,getInteractionsAsync:async()=>edges,
      createInteractionAsync:async e=>edges.push(e)};
  }
  const figma = {currentPage:page,fileKey:"W",getNodeByIdAsync:async id=>nodes[id]};
  const config = {workspaceFileKey:"W",workspacePageId:page.id,sourceFileKey:"S"};
  const {demoBaseline,autoplayFlow} = new Function("figma","config", code + "\nreturn {demoBaseline,autoplayFlow}")(figma,config);
  const base = await demoBaseline(sources);
  const go = mode => autoplayFlow(base,section.id,copies,"V1",[3,4],mode);
  return {base,page,nodes,go,copies,figma};
}

test("only copies advance, end holds, original clicks and starts survive", async()=>{
  const {go,page,nodes,base} = await fixture();
  const result = await go("build");
  assert.deepEqual(await go(),result);
  assert.deepEqual(page.flowStartingPoints,[...base.flows,{nodeId:"2:1",name:"X01 · 自动播放 · V1"}]);
  assert.equal(nodes["1:2"].edges[0].trigger.type,"ON_CLICK");
  assert.deepEqual(result.steps.map(s=>s.next),["2:2","2:3",undefined]);
  assert.equal(nodes["2:3"].edges.length,0);
  await assert.rejects(go("build"));
  assert.equal(page.flowStartingPoints.length,2);
});

test("reject isolation violations before creating interactions",async()=>{
  for (const change of [
    f=>f.copies[1]="1:2", f=>f.nodes["2:3"].parent=f.page, f=>f.figma.fileKey="S",
    f=>f.nodes["1:3"].edges.pop(), f=>f.nodes["2:3"].width++, f=>f.page.flowStartingPoints.pop(),
    f=>f.nodes["2:2"].findAll=()=>[f.nodes["2:3"]], // paired with a conflicting child below
  ]) {
    const f = await fixture();
    change(f);
    if (f.nodes["2:2"].findAll().length) f.nodes["2:3"].edges.push({trigger:{type:"AFTER_DELAY"},actions:[]});
    await assert.rejects(f.go("build"));
    assert.equal(f.nodes["2:1"].edges.length,0);
  }
});

test("recheck rejects wrong timing, clicks, jumps, looping, altered originals and lost starts",async()=>{
  for (const change of [
    f=>f.nodes["2:1"].edges[0].trigger.type="ON_CLICK", f=>f.nodes["2:2"].edges[0].trigger.delay=1,
    f=>f.nodes["2:1"].edges[0].actions[0].destinationId="1:2", f=>f.nodes["2:3"].edges.push({}),
    f=>f.nodes["1:2"].width++, f=>f.nodes["1:3"].edges.pop(), f=>f.page.flowStartingPoints.pop()
  ]) {
    const f = await fixture();
    await f.go("build");
    change(f);
    await assert.rejects(f.go());
  }
});

test("another independent flow can be added without invalidating the first",async()=>{
  const f = await fixture();
  const first = await f.go("build");
  f.page.flowStartingPoints.push({nodeId:"9:8",name:"Other"});
  assert.deepEqual(await f.go(),first);
  f.page.flowStartingPoints[0].name="Renamed";
  await assert.rejects(f.go());
});
