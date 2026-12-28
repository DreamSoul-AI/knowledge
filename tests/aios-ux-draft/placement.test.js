const test = require("node:test"), assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const code=["inspect","placement"].map(x=>fs.readFileSync(path.join(__dirname,"../../skills/product/aios-ux-draft/scripts/"+x+".js"),"utf8")).join("\n");
test("reads local bounds, rejects hidden parent, clipping and other screen",async()=>{
 const page={id:"1:1",type:"PAGE"},box={x:1600,y:90,width:1440,height:949};
 const root={id:"1:2",type:"FRAME",visible:true,parent:page,absoluteBoundingBox:box};
 const host={id:"1:3",type:"FRAME",visible:true,parent:root,absoluteBoundingBox:box};
 const n={id:"1:4",type:"INSTANCE",visible:true,parent:host,absoluteBoundingBox:{x:2020,y:214,width:600,height:290},getMainComponentAsync:async()=>({key:"form",remote:true})};
 root.children=[host];host.children=[n];
 const fg={fileKey:"W",currentPage:page,getNodeByIdAsync:async id=>[root,n].find(t=>t.id===id)};
 const read=new Function("figma","config",code+"\nreturn readPlacement")(fg,{workspaceFileKey:"W",workspacePageId:"1:1",sourceFileKey:"S",sourcePageId:"3:4"});
 const run=()=>read("1:2",{target:"1:4"});
 const result=await run();assert.deepEqual(result.target.box,[420,124,600,290]);assert.equal(result.target.key,"form");
 host.visible=false;await assert.rejects(run,/隐藏/);host.visible=true;
 host.clipsContent=true;host.absoluteBoundingBox={...box,width:900};await assert.rejects(run,/裁切/);
 host.clipsContent=false;host.parent=page;await assert.rejects(run,/不属于/);
});
