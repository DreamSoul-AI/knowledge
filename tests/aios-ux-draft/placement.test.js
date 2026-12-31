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

test("only ordered auto layout with two visible published instances is a combination",async()=>{
 const page={id:"1:1",type:"PAGE"},box={x:0,y:0,width:1400,height:900};
 const root={id:"1:2",type:"FRAME",visible:true,parent:page,absoluteBoundingBox:box};
 const group={id:"1:3",type:"FRAME",visible:true,opacity:1,rotation:0,parent:root,absoluteBoundingBox:{x:0,y:0,width:200,height:64},
   layoutMode:"VERTICAL",cornerRadius:0,fills:[],strokes:[],effects:[],itemSpacing:0,
   getInteractionsAsync:async()=>[],getSharedPluginData:()=>""};
 const row=(i)=>({id:"1:"+(4+i),type:"INSTANCE",visible:true,opacity:1,parent:group,absoluteBoundingBox:{x:0,y:32*i,width:200,height:32},
    componentProperties:{"文字#10:1":{value:i?"建议":"附件"}},getMainComponentAsync:async()=>({key:"menu",remote:true})});
 const a=row(0),b=row(1);root.children=[group];group.children=[a,b];
 const fg={fileKey:"W",currentPage:page,getNodeByIdAsync:async id=>[root,group,a,b].find(t=>t.id===id)};
 const read=new Function("figma","config",code+"\nreturn readPlacement")(fg,{workspaceFileKey:"W",workspacePageId:"1:1",sourceFileKey:"S",sourcePageId:"3:4"});
 const run=()=>read(root.id,{target:group.id});
 assert.deepEqual((await run()).target.parts.map(p=>p.props["文字"]),["附件","建议"]);
 a.type="TEXT";await assert.rejects(run,/流式库实例/);a.type="INSTANCE";
 a.visible=false;await assert.rejects(run,/隐藏/);a.visible=true;
 group.fills=[{}];await assert.rejects(run,/手绘/);group.fills=[];
 a.getMainComponentAsync=async()=>({key:"fake",remote:false});await assert.rejects(run,/远程实例/);
});

test("reads the nearest feature area, live slider events and preserved text",async()=>{
 const box={x:0,y:0,width:1440,height:949}, page={id:"1:1",type:"PAGE"};
 const section={id:"1:9",type:"SECTION",name:"M03 · 参数设置",parent:page,visible:true};
 const area={id:"1:8",type:"SECTION",name:"M",parent:page,children:[section]};
 section.parent=area;page.children=[area];
 const root={id:"1:2",parent:section,type:"FRAME",absoluteBoundingBox:box,visible:true};
 const prev={...root,id:"1:3"};
 const text={id:"1:4",parent:prev,visible:true,type:"TEXT",characters:"draft"};
 const after={...text,id:"1:5",parent:root};
 const slider={id:"1:6",type:"INSTANCE",parent:root,visible:true,absoluteBoundingBox:{x:300,y:600,width:340,height:90},
   getMainComponentAsync:async()=>({key:"v",remote:true,parent:{type:"COMPONENT_SET",name:"六档滑杆"}}),
   findAll:fn=>Array.from({length:6},(_,i)=>({name:"档位 "+(i+1),visible:true,reactions:[{trigger:{type:i?"ON_CLICK":"ON_DRAG"}}]})).filter(fn)};
 root.children=[after,slider];prev.children=[text];
 const fg={fileKey:"W",currentPage:page,getNodeByIdAsync:async id=>[root,prev,text,after,slider].find(n=>n.id===id)};
 const read=new Function("figma","config",code+"\nreturn readPlacement")(fg,{workspaceFileKey:"W",workspacePageId:"1:1",sourceFileKey:"S",sourcePageId:"3:4"});
 const run=()=>read(root.id,{target:slider.id,entryHost:slider.id,before:{source:prev.id,id:text.id},after:after.id});
 const item=await run();
 assert.deepEqual(item.chain.map(c=>c.id),[area.id,section.id]);
 assert.equal(item.area.id,section.id);assert.equal(item.target.stops,6);
 assert.deepEqual(item.target.events,["ON_DRAG","ON_CLICK"]);
 assert.deepEqual(item.before.text,item.after.text);
 text.visible=false;await assert.rejects(run,/隐藏/);
});
