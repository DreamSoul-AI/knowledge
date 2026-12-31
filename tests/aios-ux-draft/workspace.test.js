const test=require("node:test"), assert=require("node:assert/strict");
const fs=require("node:fs"),path=require("node:path");
const source=["inspect","workspace","autoplay","placement"].map(x=>fs.readFileSync(
  path.join(__dirname,"../../skills/product/aios-ux-draft/scripts/"+x+".js"),"utf8")).join("\n");
function fixture(){
  const page={id:"1:1",type:"PAGE",children:[],flowStartingPoints:[]};
  const all=[page];
  function add(name,parent=page,type="SECTION"){
    const n={name,type,id:"1:"+(all.length+1),parent,x:0,y:0,width:200,height:100,visible:true,locked:false,
      children:[],findAll:()=>[],resizeWithoutConstraints(w,h){this.width=w;this.height=h},
      appendChild(child){child.parent.children=child.parent.children.filter(x=>x!==child);child.parent=this;this.children.push(child)}};
    parent.children.push(n);all.push(n);return n;
  }
  const config={workspaceFileKey:"W",workspacePageId:page.id,sourceFileKey:"L",sourcePageId:"9:1"};
  const figma={currentPage:page,fileKey:"W",createSection:()=>add("new"),getNodeByIdAsync:async id=>all.find(n=>n.id===id)};
  const api=new Function("figma","config",source+
    "\nreturn {draftPlan,prepareDraft,finishDraft,readCanvas,stateTarget,readPlacement}")(figma,config);
  function start(key,names={}){return api.prepareDraft(key,names,api.draftPlan(key),"saved-1").ticket}
  function finish(t){return api.finishDraft(t,api.draftPlan(t.feature)).ticket}
  return {...api,add,all,page,start,finish,figma};
}

test("C batch repairs the whole letter, keeps frame IDs, playbacks and other letters",async()=>{
  const f=fixture(), {add,page}=f;
  const first=add("C01 会话管理 V1"), sixth=add("C06 下一条输入建议 V2"), third=add("C03 文本对话 V1");
  const demo=add("C03 自动播放 V1"), sub=add("C01-01 创建会话 V6"), other=add("M01 other");
  const c=add("C · 对话与任务执行"), second=add("C02 · 会话整理",c), target=add("C03-03 思考过程展示",c);
  const history=add("历史原型 · 仅供回看",c), old=add("C01 旧稿",history);
  const group=add("01 详情",target);
  const frames=["01","02"].map(s=>add("C03-03."+s+" 状态",group,"FRAME"));
  const ids=frames.map(n=>n.id);
  page.flowStartingPoints.push({nodeId:ids[0],name:"用户原型"});
  const ticket=f.start("C03-03");
  assert.equal(ticket.section,target.id);
  assert.equal(f.stateTarget(target,"C03-03","01"),frames[0]);
  for(const node of [first,second,third,sixth])assert.equal(node.parent,c);
  assert.ok(first.x<second.x && second.x<third.x && third.x<sixth.x);
  assert.equal(sub.parent,first);assert.equal(target.parent,third);
  assert.equal(other.parent,page);assert.equal(other.x,0);assert.equal(old.parent,history);
  assert.equal(demo.parent,page);assert.deepEqual(ticket.legacy,[demo.id]);
  await assert.rejects(f.readCanvas(ticket,ids,"V1","build"),/排版/);
  first.x=third.x;page.children.find(n=>n===c).appendChild(target);
  const finished=f.finish(ticket);
  assert.equal(target.parent,third);assert.ok(first.x<second.x);
  const canvas=await f.readCanvas(finished,ids,"V1","build");
  assert.deepEqual(canvas.owners,ids.map(id=>[id,target.id]));
  assert.equal(canvas.rows.length,7);
  assert.deepEqual(canvas.flows,page.flowStartingPoints);
  const before=f.draftPlan("C03-03");
  f.finish(f.start("C03-03"));
  assert.deepEqual(f.draftPlan("C03-03"),before);
  frames[0].absoluteBoundingBox={x:0,y:0,width:200,height:100};
  assert.equal((await f.readPlacement(ids[0],{target:ids[0]})).area.id,target.id);
  add("C06 自动播放 V2");
  await assert.rejects(f.readCanvas(finished,ids,"V1","build"),/播放区变化/);
});
test("duplicate outside selected path, mixed, locked, missing parent and concurrent changes stop before creation",()=>{
  for(const condition of ["duplicate","locked","mixed","missing","concurrent","backup","page"]){
    const f=fixture(), old=f.add("C01 · one");
    const before=f.draftPlan("C06");
    if(condition==="duplicate")f.add("C01 · two");
    if(condition==="locked")old.locked=true;
    if(condition==="mixed")f.add("C02 · C04");
    if(condition==="missing")f.add("C02-01 · new");
    if(condition==="concurrent")old.x++;
    if(condition==="page")f.figma.currentPage={id:"9:9"};
    const count=f.all.length;
    assert.throws(()=>f.prepareDraft("C06",{C:"module",C06:"six"},
      condition==="concurrent"?before:f.draftPlan("C06"),condition==="backup"?null:"v1"));
    assert.equal(f.all.length,count);assert.equal(old.parent,f.page);
  }
});
test("new feature, pending draft and existing numbered subgroups remain independent",async()=>{
  for(const code of ["C02-01","未关联页面"]){
    const f=fixture(),ticket=f.start(code,{C:"module",C02:"two","C02-01":"one"});
    const node=f.all.find(n=>n.id===ticket.section);
    const frameIds=[f.add("a",node,"FRAME").id,f.add("b",node,"FRAME").id];
    const final=f.finish(ticket);
    const report=await f.readCanvas(final,frameIds,"V1","build");
    assert.equal(report.ticket.section,node.id);
    assert.equal(f.start(code).section,node.id);
    const foreign=f.add("foreign",f.page,"FRAME");
    await assert.rejects(f.readCanvas(final,[frameIds[0],foreign.id],"V1","build"));
  }
});
