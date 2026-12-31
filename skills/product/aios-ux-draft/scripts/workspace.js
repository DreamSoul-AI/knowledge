// Append after inspect.js. All helpers operate on original sections only.
function areaCode(s){
  if(s.type!=="SECTION" || /自动播放|演示副本|autoplay/i.test(s.name)) return "";
  const m=s.name.match(/^([A-Z](?:\d{2,}(?:-\d+)*)?)(?=\s|·|｜|\/|$)/);
  if(!m)return "";
  const rest=s.name.slice(m[0].length).replace(/(?:UX\s*)?V\d+(\.\d+)*$/i,"");
  if(/(?:^|[\s·｜/])[A-Z]\d{2,}(?:-\d+)*(?=[\s·｜/]|$)/.test(rest))return "mixed";
  return m[1];
}
function areaPath(code){
  if(!/^[A-Z]\d{2,}(-\d+)*$/.test(code))throw Error("需核实完整编号");
  const parts=code.split("-");
  return [code[0],...parts.map((_,i)=>parts.slice(0,i+1).join("-"))];
}
function compareCodes(a,b){
  if(a[0]!==b[0])return a[0]<b[0]?-1:1;
  const x=a.slice(1).split("-").map(Number),y=b.slice(1).split("-").map(Number);
  for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];
  return x.length-y.length;
}
function originalAreas(page){
  const out=[];
  function walk(n){
    for(const c of n.children||[]){
      if(c.type!=="SECTION"||/^历史原型|自动播放|演示副本|autoplay/i.test(c.name))continue;
      out.push(c);walk(c);
    }
  }
  walk(page);return out;
}
function planArea(code){
  requireFile(config.workspaceFileKey);
  const page=figma.currentPage;
  if(page.id!==config.workspacePageId)throw Error("核对团队设计页");
  const all=originalAreas(page);
  return areaPath(code).map(key=>({key,ids:all.filter(s=>areaCode(s)===key).map(s=>s.id)}));
}
// Read the whole page. Ignore only explicitly archived subtrees; retain the IDs
// of pre-existing replay sections so a new one cannot be mistaken for history.
function draftInventory(feature) {
  requireFile(config.workspaceFileKey);
  const page=figma.currentPage;
  if(page.id!==config.workspacePageId || !feature || feature!==feature.trim())
    throw Error("核对团队设计页和功能名");
  const numbered=/^[A-Z]\d{2,}(-\d+)*$/.test(feature);
  const list=[], legacy=[], pending=[];
  const relevant=key=>numbered && key && key[0]===feature[0];
  function visit(parent,owner="",blocked=false,history=false) {
    for(const n of parent.children){
      if(n.type!=="SECTION")continue;
      const disabled=blocked||n.locked||!n.visible;
      const archived=history||/^历史原型(?:\s|·|$)/.test(n.name);
      if(/自动播放|演示副本|autoplay/i.test(n.name)){
        legacy.push(n.id);continue;
      }
      const key=areaCode(n);
      if(!archived){
        if(key==="mixed" && (relevant(owner)||relevant(n.name)||n.name.includes(feature)))
          throw Error("先核对混合分区 "+n.id);
        if(relevant(key)){
          if(disabled || (owner && !relevant(owner)) || (parent!==page&&!areaCode(parent)))
            throw Error("先核对锁定、隐藏或跨区内容 "+n.id);
          list.push({node:n,key});
        }
        if(!numbered && n.name.startsWith(feature+" ") && n.name.includes("待关联")){
          if(parent!==page)throw Error("请核实待关联分区归属");
          if(disabled)throw Error("待关联稿不可写");
          pending.push(n);
        }
      }
      visit(n,key||owner,disabled,archived);
    }
  }
  visit(page);
  return {page,numbered,list,pending,legacy:legacy.sort()};
}
function draftStamp(value){
  const text=JSON.stringify(value);
  let h=2166136261;
  for(let i=0;i<text.length;i++)h=Math.imul(h^text.charCodeAt(i),16777619);
  return (h>>>0).toString(16).padStart(8,"0");
}
function draftPlan(feature) {
  const {page,numbered,list,pending,legacy}=draftInventory(feature);
  const rows=(numbered?list.map(r=>r.node):pending).map(n=>({
    id:n.id,name:n.name,parent:n.parent.id,x:n.x,y:n.y,width:n.width,height:n.height,
    children:draftStamp(n.children.map(c=>[c.id,c.name,c.x,c.y,c.width,c.height,c.locked,c.visible]))
  }));
  return {feature,file:config.workspaceFileKey,page:page.id,rows,legacy};
}
function draftParent(key){
  return key.length===1?null:key.includes("-")?key.slice(0,key.lastIndexOf("-")):key[0];
}
function draftKeys(feature,list,names) {
  const nodes=new Map(), keys=new Set(areaPath(feature));
  for(const {key,node} of list){
    if(nodes.has(key))throw Error("同编号多稿，先核对版本、独有内容及入链 "+key);
    nodes.set(key,node);
    if(key.length>1)for(const k of areaPath(key))keys.add(k);
  }
  for(const k of keys)if(!nodes.has(k) && (!names[k]?.trim() ||
      areaCode({type:"SECTION",name:k+" · "+names[k]})!==k))
    throw Error("缺经核实的模块或父功能名 "+k);
  const order=[...keys].sort((a,b)=>a===b?0:a.length===1?-1:b.length===1?1:compareCodes(a,b));
  for(let i=1;i<order.length;i++)if(order[i-1].length>1&&!compareCodes(order[i-1],order[i]))
    throw Error("存在等价编号，请先核对 "+order[i]);
  return {nodes,order};
}
function overlaps(a,b){
  return a.x<b.x+b.width && a.x+a.width>b.x && a.y<b.y+b.height && a.y+a.height>b.y;
}
// Leave already ordered sections and unnumbered state groups in place.
function layoutArea(section){
  const sorted=section.children.filter(n=>areaCode(n)&&areaCode(n)!=="mixed")
    .sort((a,b)=>compareCodes(areaCode(a),areaCode(b)));
  const fixed=section.children.filter(n=>!sorted.includes(n));
  if(sorted.some((s,i)=>s.x<0||s.y<0||(i&&s.x<sorted[i-1].x+sorted[i-1].width)||
      fixed.some(f=>overlaps(f,s)))){
    let x=160;
    const y=Math.max(0,...fixed.map(n=>n.y+n.height))+160;
    for(const s of sorted){s.x=x;s.y=y;x+=s.width+160}
  }
  const w=Math.max(section.width,...section.children.map(n=>n.x+n.width+80));
  const h=Math.max(section.height,...section.children.map(n=>n.y+n.height+80));
  if(w>section.width||h>section.height)section.resizeWithoutConstraints(w,h);
}
function safeTop(page,top){
  const others=page.children.filter(n=>n.id!==top.id);
  if(others.some(n=>overlaps(n,top)))top.y=320+Math.max(0,...others.map(n=>n.y+n.height));
}
function sameDraftPlan(plan,expected){
  const snapshot=p=>[p.feature,p.file,p.page,p.legacy,p.rows.map(r=>[
    r.id,r.parent,r.name,r.x,r.y,r.width,r.height,r.children])];
  return expected && JSON.stringify(snapshot(plan))===JSON.stringify(snapshot(expected));
}
function prepareDraft(feature,names,expected,checkpoint){
  const plan=draftPlan(feature);
  if(!sameDraftPlan(plan,expected))throw Error("分区已变，重新扫描并核对差异");
  const {page,numbered,list,pending,legacy}=draftInventory(feature);
  if(plan.rows.length && !(typeof checkpoint==="string" && checkpoint.trim()))
    throw Error("先保存并核实更新前命名版本");
  const createdNodeIds=[],mutatedNodeIds=[];
  function create(title,parent){
    const s=figma.createSection();s.name=title;
    if(parent.id!==page.id)parent.appendChild(s);
    s.resizeWithoutConstraints(1800,1240);s.x=160;s.y=160;
    createdNodeIds.push(s.id);return s;
  }
  let section;
  if(numbered){
    const {nodes,order}=draftKeys(feature,list,names);
    // Parent first, then resize bottom-up. No await between snapshot and writes.
    for(const k of order){
      const parent=nodes.get(draftParent(k))||page;
      if(!nodes.has(k))nodes.set(k,create(k+" · "+names[k],parent));
      else {
        const s=nodes.get(k);
        if(s.parent.id!==parent.id){parent.appendChild(s);s.x=160;s.y=160}
        mutatedNodeIds.push(s.id);
      }
    }
    for(const k of order.reverse())layoutArea(nodes.get(k));
    safeTop(page,nodes.get(feature[0]));
    section=nodes.get(feature);
  }else{
    if(pending.length>1)throw Error("多个待关联稿，先核对");
    section=pending[0]||create(feature+" · 待关联",page);
    if(pending.length)mutatedNodeIds.push(section.id);
    safeTop(page,section);
  }
  const ticket={feature,file:plan.file,page:plan.page,section:section.id,legacy,
    placed:draftPlan(feature).rows.map(r=>[r.id,r.parent])};
  return {ticket,createdNodeIds,mutatedNodeIds};
}
function draftOwner(frame){
  let s=frame.parent;
  while(s && s.type==="SECTION"){
    if(/^历史原型|自动播放|演示副本|autoplay/i.test(s.name))throw Error("不能使用历史或演示画板");
    if(areaCode(s)||s.name.includes("待关联"))return s.id;
    s=s.parent;
  }
  throw Error("原稿缺所属功能区");
}
function checkTicket(ticket){
  const plan=draftPlan(ticket.feature);
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  if(ticket.file!==plan.file||ticket.page!==plan.page||
    !equal(ticket.legacy,plan.legacy)||!equal(ticket.placed,plan.rows.map(r=>[r.id,r.parent]))||
    !plan.rows.some(r=>r.id===ticket.section))throw Error("分区或播放区变化，请重新核对");
  return plan;
}
function finishDraft(ticket,expected){
  const plan=draftPlan(ticket.feature);
  if(!sameDraftPlan(plan,expected))throw Error("画布变化，请重新核对");
  if(ticket.page!==plan.page||ticket.file!==plan.file||
     JSON.stringify(ticket.legacy)!==JSON.stringify(plan.legacy)||
     JSON.stringify(ticket.placed.map(pair=>pair[0]).sort())!==JSON.stringify(plan.rows.map(r=>r.id).sort()))
    throw Error("出现新增或缺失分区，请重新定位并核对");
  const {page,numbered,list,pending}=draftInventory(ticket.feature);
  if(numbered){
    const {nodes,order}=draftKeys(ticket.feature,list,{});
    if(nodes.get(ticket.feature)?.id!==ticket.section)throw Error("功能区已变化");
    for(const key of order){
      const n=nodes.get(key),parent=nodes.get(draftParent(key))||page;
      if(n.parent.id!==parent.id){parent.appendChild(n);n.x=160;n.y=160}
    }
    for(const key of order.reverse())layoutArea(nodes.get(key));
    safeTop(page,nodes.get(ticket.feature[0]));
  }else safeTop(page,pending[0]);
  const placed=draftPlan(ticket.feature).rows;
  const finished={...ticket,placed:placed.map(r=>[r.id,r.parent]),finished:draftStamp(placed)};
  return {ticket:finished,mutatedNodeIds:plan.rows.map(r=>r.id)};
}
async function readCanvas(ticket,sources,version,stage){
  if(!["build","played","confirmed"].includes(stage))throw Error("指定本次回读阶段");
  const baseline=await demoBaseline(sources);
  const owners=[];
  for(const id of new Set(sources)){
    const n=await demoFrame(id,figma.currentPage);
    owners.push([id,draftOwner(n)]);
  }
  const plan=checkTicket(ticket);
  if(ticket.finished!==draftStamp(plan.rows))throw Error("需完成排版并重新回读");
  if(owners.some(pair=>pair[1]!==ticket.section))throw Error("播放画板不在本次功能区");
  return {stage,ticket,version,original:baseline.original,owners,flows:baseline.flows,legacy:plan.legacy,
    rows:plan.rows.map(({children,...r})=>r)};
}
// Match only the exact original state. An existing frame must be edited in place.
function stateTarget(section,code,state){
  if(areaCode(section)!==code||!/^\d+$/.test(state))throw Error("原稿或状态号错误");
  const frames=[];
  function collect(s){
    for(const n of s.children){
      if(n.type==="FRAME")frames.push(n);
      if(n.type==="SECTION"&&!areaCode(n)&&!/^历史原型|自动播放|演示副本|autoplay/i.test(n.name))collect(n);
    }
  }
  collect(section);
  const hits=frames.filter(f=>
    (f.name.startsWith(code+"."+state+" ")||f.name.startsWith(code+" · "+state+" ")));
  if(hits.length>1)throw Error("同状态多份，先核对版本");
  return hits[0]||null;
}

// A saved version and an audited list of equivalent, superseded frames are mandatory.
// No heuristic deletion by suffix, timestamp, creation order or similar title.
async function retireSuperseded(code,expected,decision){
  const {current,obsolete,checkpoint,proof,linksChecked}=decision;
  if(!checkpoint||!proof||!linksChecked||!Array.isArray(obsolete)||!obsolete.length ||
     JSON.stringify(planArea(code))!==JSON.stringify(expected))throw Error("先备份、核对版本和引用");
  const ids=expected[expected.length-1].ids;
  const live=await figma.getNodeByIdAsync(current);
  if(!live||areaCode(live)!==code||!ids.includes(current))throw Error("保留稿编号有误");
  const frames=live.children.filter(n=>n.type==="FRAME");
  const drop=[];
  for(const id of obsolete){
    const old=await figma.getNodeByIdAsync(id);
    if(id===current||!ids.includes(id)||!old||old.locked||areaCode(old)!==code||
       old.children.some(c=>c.type==="SECTION"||c.locked)||
       old.children.some(c=>c.type==="FRAME"&&!decision.covered[c.id])||
       old.children.some(c=>c.type==="FRAME"&&!frames.some(f=>f.id===decision.covered[c.id]))||
       old.children.some(c=>!["FRAME","TEXT"].includes(c.type))||
       old.findAll(n=>n.type==="COMPONENT"||n.type==="COMPONENT_SET").length)
      throw Error("含独有内容、子区、锁定内容或母组件，请先保留并核对");
    drop.push(old);
  }
  if(new Set([current,...obsolete]).size!==ids.length||new Set(obsolete).size!==obsolete.length)
    throw Error("清单不符");
  const retired=drop.map(n=>n.id);
  for(const n of drop)n.remove();
  return retired;
}
