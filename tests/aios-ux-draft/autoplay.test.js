// V4 plays a standalone HTML file. Figma is read only during export.
const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const script = file => fs.readFileSync(path.join(__dirname, "../../skills/product/aios-ux-draft/scripts", file), "utf8");
const makeBaseline = new Function("figma","config",script("autoplay.js")+"\nreturn demoBaseline");
const config = {workspacePageId:"1:1",workspaceFileKey:"W",sourceFileKey:"L"};

function frames() {
  const page = {id:"1:1",type:"PAGE",flowStartingPoints:[{nodeId:"9:1",name:"existing"}]};
  const section = {id:"1:4",type:"SECTION",visible:true,parent:page};
  const nodes = ["1:2","1:3"].map(id=>({type:"FRAME",id,parent:section,visible:true,findAll:()=>[],
    getInteractionsAsync:async()=>[{trigger:{type:"ON_CLICK"}}]}));
  const figma={currentPage:page,fileKey:"W",skipInvisibleInstanceChildren:true,
    getNodeByIdAsync:async id=>nodes.find(n=>n.id===id)};
  return {figma,section,nodes,read:makeBaseline(figma,config)};
}
test("baseline keeps original interactions and does not create playback flows",async()=>{
  const {read,nodes,figma}=frames();
  const initial=JSON.stringify([nodes,figma.currentPage]);
  const a=await read(["1:2","1:3"]);
  assert.equal(JSON.stringify([nodes,figma.currentPage]),initial);
  assert.deepEqual(a.flows,[{nodeId:"9:1",name:"existing"}]);
  assert.equal(figma.skipInvisibleInstanceChildren,false);
  assert.deepEqual(await read(a.sources),a);
  nodes[0].getInteractionsAsync=async()=>[];
  assert.notEqual((await read(a.sources)).original,a.original);
});
test("wrong file, wrong page, hidden section, missing frame and repeated state fail",async()=>{
  for(const modify of [x=>x.figma.fileKey="L",x=>x.figma.currentPage.id="other",
                       x=>x.section.visible=false,x=>x.nodes[0].locked=true]){
    const x=frames();modify(x);await assert.rejects(x.read(["1:2","1:3"]));
  }
  await assert.rejects(frames().read(["1:2","1:2"]));
  await assert.rejects(frames().read(["1:2","1:5"]));
});

async function runPlayer(fail=false){
  const raw=script("player.html").split("<script>")[1].split("</script>")[0];
  const dom={}, history=[], delays=[];
  const querySelector=k=>dom[k]??={style:{},append(){}};
  const payload={version:"V2",feature:"M01",images:{A:"first",B:"last"},
    steps:[{source:"A",title:"drag",ms:2100,at:[.2,.4],to:[.6,.4]},{source:"B",title:"result",ms:2200}]};
  querySelector("#data").textContent=JSON.stringify(payload);
  querySelector("img").decode=async()=>{if(fail)throw Error("bad image");history.push(dom.img.src)};
  vm.runInNewContext(raw,{document:{querySelector,createElement:()=>({})},
    setTimeout:(fn,ms)=>{delays.push(ms);fn()}});
  await new Promise(resolve=>setImmediate(resolve));
  return {dom,history,delays};
}
test("offline playback starts without clicks, drags, shows result and replays from menu",async()=>{
  const {dom,history,delays}=await runPlayer();
  assert.deepEqual(history,["first","last"]);
  assert.equal(dom.i.style.left,"60%");
  assert.equal(delays.reduce((a,b)=>a+b),4300);
  assert.equal(dom.section.hidden,false);
  assert.equal(dom.figure.hidden,true);
  assert.equal(dom.progress.value,2);
  dom.button.onclick();
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(history,["first","last","first","last"]);
});
test("failed image must not report completion",async()=>{
  const {dom}=await runPlayer(true);
  assert.match(dom.span.textContent,/失败/);
  assert.notEqual(dom.section.hidden,false);
});
