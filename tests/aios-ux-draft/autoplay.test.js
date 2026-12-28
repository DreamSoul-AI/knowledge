const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const code = fs.readFileSync(path.join(__dirname, "../../skills/product/aios-ux-draft/scripts/autoplay.js"),"utf8");

async function fixture(long = false) {
  const page = {type:"PAGE",id:"1:1",flowStartingPoints:[{nodeId:"1:2",name:"Original"}]};
  const nodes = {};
  const section = nodes["2:0"] = {type:"SECTION",visible:true,id:"2:0",parent:page,name:"X01 · 自动播放 · V1"};
  const sources = long ? ["1:2","1:2","1:2","1:2","1:3","1:4","1:4","1:4","1:4","1:5"] : ["1:2","1:2","1:3"];
  const copies = sources.map((_,i)=>long ? "4:"+(i+1) : "2:"+(i+1));
  let idCounter = 0;
  function layer(name,children=[]) {
    const edges=[];
    return {name,children,id:"3:"+(++idCounter),visible:true,opacity:1,type:"FRAME",width:100,height:80,
      x:0,y:0,edges,getInteractionsAsync:async()=>edges,createInteractionAsync:async e=>edges.push(e),
      findAll(fn=()=>true){return this.children.flatMap(c=>[c,...c.findAll()]).filter(fn)}};
  }
  const menu = nodes["2:9"] = layer("Menu",[layer("▶ 自动播放全部")]);
  Object.assign(menu,{parent:section,id:"2:9"});
  for(const id of new Set([...sources,...copies])){
    const text = () => Object.assign(layer("label"),{type:"TEXT",characters:"Caption"});
    const guide = layer("自动演示导览",[layer("返回目录"),layer("进度"),text(),text(),text(),text()]);
    const n = nodes[id] = layer("Frame",sources.includes(id) ? [] :
      [layer("业务画面"),guide,Object.assign(layer("指针"),{x:id===copies[0]?0:id==="4:9"?75:50})]);
    Object.assign(n,{id,parent:sources.includes(id)?page:section});
    if (sources.includes(id)) n.edges.push({trigger:{type:"ON_CLICK"},actions:[]});
  }
  for(const parent of Object.values(nodes)) {
    for(const child of parent.findAll?.()||[]) child.parent=parent;
  }
  const figma = {currentPage:page,fileKey:"W",getNodeByIdAsync:async id=>nodes[id]};
  const config = {workspaceFileKey:"W",workspacePageId:page.id,sourceFileKey:"S"};
  const {demoBaseline,autoplayFlow} = new Function("figma","config", code + "\nreturn {demoBaseline,autoplayFlow}")(figma,config);
  const base = await demoBaseline(sources);
  const cues = long ? ["state","move","press","ripple","state","state","move","press","drag","state"]
    .map((phase,i)=>({phase,scene:i<5?1:2,delay:phase==="state"?2:0.04})) : [{phase:"state",scene:1,delay:1},{phase:"drag",scene:1,delay:0.07},{phase:"state",scene:1,delay:3}];
  const go = mode => autoplayFlow(base,section.id,copies,"V1",menu.id,cues,mode);
  const batch = new Function("figma","config",code+"\nreturn demoBatch")(figma,config);
  const staged=(mode,reports)=>autoplayFlow(base,section.id,copies,"V1",menu.id,cues,mode,reports);
  return {base,page,nodes,go,copies,figma,batch,staged};
}

test("only copies advance, end returns to menu, original clicks and starts survive", async()=>{
  const {go,page,nodes,base} = await fixture();
  const result = await go("build");
  assert.deepEqual(await go(),result);
  assert.deepEqual(page.flowStartingPoints,[...base.flows,{nodeId:"2:9",name:"X01 · 自动播放 · V1"}]);
  assert.equal(nodes["1:2"].edges[0].trigger.type,"ON_CLICK");
  assert.deepEqual(result.steps.map(s=>s.next),["2:2","2:3","2:9"]);
  assert.equal(nodes["2:9"].children[0].edges[0].actions[0].destinationId,"2:1");
  assert.deepEqual(result.steps.map(s=>s.transition),["SMART_ANIMATE","SMART_ANIMATE","DISSOLVE"]);
  await assert.rejects(go("build"));
  assert.equal(page.flowStartingPoints.length,2);
});

test("reject isolation violations before creating interactions",async()=>{
  for (const change of [
    f=>f.copies[1]="1:2", f=>f.nodes["2:3"].parent=f.page, f=>f.figma.fileKey="S",
    f=>f.nodes["1:3"].edges.pop(), f=>f.nodes["2:3"].width++, f=>f.page.flowStartingPoints.pop(),
    f=>f.nodes["2:2"].children[0].edges.push({trigger:{type:"AFTER_DELAY"},actions:[]}),
    f=>f.nodes["2:2"].children.pop(), f=>f.nodes["2:2"].children[2].x=0,
    f=>f.nodes["2:2"].children[1].children.splice(1,1),
  ]) {
    const f = await fixture();
    change(f);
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

test("two guided scenes pass the offline handoff check, mid-play link fails", async()=>{
  const {go} = await fixture(true);
  const wiring = await go("build");
  assert.equal(wiring.steps[2].transition,"SMART_ANIMATE");
  assert.equal(wiring.steps[4].transition,"DISSOLVE");
  assert.equal(wiring.steps[7].duration,0.25);
  const temp = fs.mkdtempSync(path.join(require("node:os").tmpdir(),"guided-demo-"));
  const url = "https://www.figma.com/proto/W/A?page-id=1-1&node-id=4-1&starting-point-node-id=2-9";
  const request = {wiring,workspaceFileKey:"W",version:"V1",qaPassed:true,autoplay:url,
    frame:"https://www.figma.com/design/W/A?node-id=1-2",
    playback:{url,version:"V1",original:wiring.original,demo:wiring.demo,noInput:true,finished:true,
      observed:[["4:1",0,"Open"],["4:5",4,"Panel appeared"],["4:6",6,"Slider"],["4:10",10,"Value updated"],
        ["2:9",12.5,"Directory"]].map(([id,seconds,visible])=>({id,seconds,visible}))}};
  const input = path.join(temp,"request.json");
  function check() {
    fs.writeFileSync(input,JSON.stringify(request));
    return require("node:child_process").spawnSync("python3",["-B",
      path.resolve(__dirname,"../../skills/product/aios-ux-draft/scripts/review.py"),input,"--check-only"],
      {encoding:"utf8",env:{...process.env,HOME:temp,USERPROFILE:temp}});
  }
  try {
    assert.match(check().stderr,/承载检查/);
    const states=[...new Set(wiring.steps.filter(s=>s.phase==="state").map(s=>s.source))];
    request.placement={original:wiring.original,
      plan:states.map(source=>({source,quote:"工作台",kind:"page",trigger:"打开",basis:"fixture",result:"显示",observed:"工作台",matched:true})),
      reads:states.map(source=>({source,frame:[0,0,1440,949],target:{id:source,box:[0,0,1440,949],path:[]}}))};
    request.placement.plan[1].quote="在对话框内完成修改";
    assert.match(check().stderr,/原文指定对话框/);
    request.placement.plan[1].quote="工作台";
    assert.match(check().stderr,/原稿须按功能分区/);
    for(const item of request.placement.reads) item.area={id:"1:9",name:"X01 · 工作台"};
    const result = check();
    assert.equal(result.status,0,result.stderr);
    assert.equal(JSON.parse(result.stdout).steps,10);
    request.autoplay = request.playback.url = url.replace("4-1","4-3");
    assert.notEqual(check().status,0);
  } finally {
    fs.unlinkSync(input);
    fs.rmdirSync(temp);
  }
});

test("baseline uses the same visibility settings as template inspection",async()=>{
 const {go,figma}=await fixture();
 figma.skipInvisibleInstanceChildren=true;
 await go("build");
 assert.equal(figma.skipInvisibleInstanceChildren,false);
});
test("cannot smuggle a new action into the demo",async()=>{
 const {go,nodes,copies}=await fixture();
 const body=nodes[copies[0]].children[0];
 body.edges.push({trigger:{type:"ON_CLICK"},actions:[{type:"OPEN_OVERLAY"}]});
 await assert.rejects(()=>go("build"),/冲突/);
});

test("only matching inactive library conditions survive; a changed copy still fails",async()=>{
 const {nodes,base,go,copies,figma}=await fixture();
 const edge={id:"832:52",trigger:{type:"ON_CLICK"},actions:[{type:"CONDITIONAL"},{type:"UNSUPPORTED"}]};
 const add=(parent)=>{const n={id:"button-"+parent.id,name:"置顶操作",type:"INSTANCE",visible:false,parent,
  getMainComponentAsync:async()=>({key:"row",remote:true}),getInteractionsAsync:async()=>[n.edge],edge,findAll:()=>[]};
  parent.children.push(n);return n};
 add(nodes["1:2"]);
 const hidden=add(nodes[copies[0]].children[0]);
 const cfg = {workspaceFileKey:"W",workspacePageId:"1:1",sourceFileKey:"S"};
 const fn=new Function("figma","config",code+"\nreturn demoBaseline")(figma,cfg);
 Object.assign(base,await fn(base.sources));
 await go("build");
 hidden.visible=true;
 await assert.rejects(()=>go("check"),/冲突/);
 hidden.visible=false;
 hidden.edge={...edge,id:"100:101"};
 await assert.rejects(()=>go("check"),/冲突/);
});

test("batched demo requires all receipts, fresh copies and a separate readback",async()=>{
 const {base,batch,staged,copies,nodes}=await fixture();
 const reports=[...await batch(base,copies,0,2),...await batch(base,copies,2,2)];
 await assert.rejects(()=>staged("build",reports.slice(1)),/缺分批/);
 const b=nodes[copies[0]].children[0];
 b.width++;
 await assert.rejects(()=>staged("build",reports));
 b.width--;
 b.edges.push({trigger:{type:"AFTER_DELAY"},actions:[]});
 await assert.rejects(()=>staged("build",reports),/副本已变/);
 b.edges.pop();
 assert.equal((await staged("build",reports)).pendingReadback,true);
 assert.equal((await staged("check",reports)).steps.length,3);
});
test("T01 guide must sit above the unscaled business frame",async()=>{
 const {nodes,copies,go}=await fixture();
 for(const id of copies){
   const f=nodes[id],body=f.children[0];
   body.getSharedPluginData=()=>"T01.v1";
   body.x=0;body.y=0;
 }
 await assert.rejects(()=>go("build"),/导览不能/);
 for(const id of copies){
   const f=nodes[id];f.height+=f.children[1].height;
   f.children[0].y=f.children[1].height;
 }
 assert.equal((await go("build")).steps.length,3);
});
