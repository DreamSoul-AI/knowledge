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
      if(c.type!=="SECTION"||/自动播放|演示副本|autoplay/i.test(c.name))continue;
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
// Preserve the section ID, original frames, local prototype connections and all child features.
// Layout in the same section coordinate space. Keep non-section children in place.
function layoutArea(section){
  const sorted=section.children.filter(n=>areaCode(n)&&areaCode(n)!=="mixed")
    .sort((a,b)=>compareCodes(areaCode(a),areaCode(b)));
  if(!sorted.length)return;
  const fixed=section.children.filter(n=>!sorted.includes(n));
  if(sorted.some((s,i)=>section.children[fixed.length+i].id!==s.id)){
    for(const s of sorted)section.appendChild(s);
  }
  const y=Math.max(0,...fixed.map(n=>n.y+n.height))+160;
  let x=160;
  for(const s of sorted){s.x=x;s.y=y;x+=s.width+160}
  const w=Math.max(x,...fixed.map(n=>n.x+n.width+160)), h=y+Math.max(...sorted.map(s=>s.height))+160;
  section.resizeWithoutConstraints(w,h);
  x=160;
  for(const s of sorted){s.x=x;s.y=y;x+=s.width+160}
}
async function ensureArea(code,names,expected,checkpoint){
  const plan=planArea(code),page=figma.currentPage;
  if(JSON.stringify(plan)!==JSON.stringify(expected))throw Error("分区已变，请重新读取");
  const chain=[];
  for(const r of plan){
    if(r.ids.length>1)throw Error("同编号多份旧稿，请先按已核实版本归并 "+r.key);
    const s=r.ids.length ? await figma.getNodeByIdAsync(r.ids[0]) : null;
    if(s && (s.locked||!s.visible||!checkpoint))throw Error("旧稿需命名版本及写权限");
    if(!s&&!names[r.key])throw Error("缺模块或功能名 "+r.key);
    chain.push(s);
  }
  let parent=page;
  for(let i=0;i<plan.length;i++){
    const key=plan[i].key;
    let s=chain[i];
    if(!s){
      s=figma.createSection();s.name=key+" · "+names[key];
      s.resizeWithoutConstraints(1800,1240);chain[i]=s;
      if(!i){s.x=0;s.y=320+Math.max(0,...page.children.filter(n=>n!==s).map(n=>n.y+n.height))}
    }
    if(s.parent.id!==parent.id)parent.appendChild(s);
    parent=s;
  }
  for(const s of chain.slice().reverse())layoutArea(s);
  const top=chain[0];
  // Do not push unrelated modules. Relocate only this module into free space.
  const others=page.children.filter(n=>n!==top);
  if(others.some(n=>n.x<top.x+top.width&&n.x+n.width>top.x&&n.y<top.y+top.height&&n.y+n.height>top.y))
    top.y=320+Math.max(0,...others.map(n=>n.y+n.height));
  return {module:top.id,section:parent.id,plan:planArea(code)};
}
// Match only the exact original state. An existing frame must be edited in place.
function stateTarget(section,code,state){
  if(areaCode(section)!==code||!/^\d+$/.test(state))throw Error("原稿或状态号错误");
  const hits=section.children.filter(f=>f.type==="FRAME" &&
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
