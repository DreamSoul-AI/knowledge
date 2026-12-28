// Pass the verified Figma fields only. See references/template.md.
function requireFile(expected) {
  const actual = figma.fileKey || config.activeFileKey;
  if (!expected || !actual || actual !== expected ||
      !config.workspacePageId || !config.sourcePageId ||
      config.workspaceFileKey === config.sourceFileKey) throw Error("Verify Figma file and page bindings");
}
// Read the published asset in the destination. Never copy unpublished changes.
async function publishedProof(keys) {
  requireFile(config.workspaceFileKey);
  const result=[];
  for(const key of new Set(keys)){
    const m=await figma.importComponentByKeyAsync(key);
    if(!m?.remote || m.key!==key) throw Error("非线上母件");
    const family=m.parent?.type==="COMPONENT_SET"?m.parent:m;
    result.push({file:config.workspaceFileKey,key,remote:m.remote,family:family.key,name:family.name,
      variant:m.name,width:m.width,height:m.height,properties:Object.keys(family.componentPropertyDefinitions)});
  }
  return result;
}
async function verifySource(keys, proof=[]) {
  requireFile(config.sourceFileKey);
  if(!Array.isArray(keys)||!keys.length||keys.length>64) throw Error("Expected 1–64 keys");
  const page=await figma.getNodeByIdAsync(config.sourcePageId);
  if(page?.type!=="PAGE") throw Error("AIOS source page unavailable");
  await figma.setCurrentPageAsync(page);
  const wanted=new Set(keys), matches=[], invalid=[], publishedOnly=[];
  for(const n of page.findAllWithCriteria({types:["COMPONENT"]})){
    if(n.remote||!wanted.has(n.key)) continue;
    const family=n.parent.type==="COMPONENT_SET"?n.parent:n;
    if(!family.name.startsWith("aios/")) continue;
    const state=await family.getPublishStatusAsync();
    if(state==="CHANGED" && proof.some(p=>p.remote===true && p.key===n.key &&
      p.family===family.key && p.file===config.workspaceFileKey && p.name===family.name &&
      p.variant===n.name && p.width===n.width && p.height===n.height)) publishedOnly.push(n.id);
    else if(state!=="CURRENT") invalid.push([n.id,state]);
    matches.push(n.id);wanted.delete(n.key);
  }
  return {passed:matches.length===keys.length&&!wanted.size&&!invalid.length,matched:matches.length,sourceIds:matches,missing:[...wanted],invalid,publishedOnly};
}

// Resolve by exact source family, never by display name in the destination.
async function readModelAssets() {
  requireFile(config.sourceFileKey);
  const page=await figma.getNodeByIdAsync(config.sourcePageId);
  if(page?.type!=="PAGE") throw Error("缺 AIOS 源页");
  await figma.setCurrentPageAsync(page);
  const sets=page.findAllWithCriteria({types:["COMPONENT_SET"]});
  const entries=[];
  for (const label of ["消息输入 · 左侧选模","六档滑杆","订阅数据确认","选模指示"]) {
    const matches=sets.filter(n=>!n.remote && n.name==="aios/模型与会话/"+label);
    if(matches.length!==1) throw Error("请核实源页组件 "+label);
    const set=matches[0],status=await set.getPublishStatusAsync();
    entries.push({label,status,variants:set.children.map(n=>({name:n.name,key:n.key,width:n.width,height:n.height}))});
  }
  return entries;
}
