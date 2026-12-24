// Pass the verified Figma fields only. See references/template.md.
function requireFile(expected) {
  const actual = figma.fileKey || config.activeFileKey;
  if (!expected || !actual || actual !== expected ||
      !config.workspacePageId || !config.sourcePageId ||
      config.workspaceFileKey === config.sourceFileKey) throw Error("Verify Figma file and page bindings");
}
async function verifySource(keys) {
  requireFile(config.sourceFileKey);
  if(!Array.isArray(keys)||!keys.length||keys.length>64) throw Error("Expected 1–64 keys");
  const page=await figma.getNodeByIdAsync(config.sourcePageId);
  if(page?.type!=="PAGE") throw Error("AIOS source page unavailable");
  await figma.setCurrentPageAsync(page);
  const wanted=new Set(keys), matches=[], invalid=[];
  for(const n of page.findAllWithCriteria({types:["COMPONENT"]})){
    if(n.remote||!wanted.has(n.key)) continue;
    const family=n.parent.type==="COMPONENT_SET"?n.parent:n;
    if(!family.name.startsWith("aios/")) continue;
    const state=await family.getPublishStatusAsync();
    if(state!=="CURRENT") invalid.push([n.id,state]);
    matches.push(n.id);wanted.delete(n.key);
  }
  return {passed:matches.length===keys.length&&!wanted.size&&!invalid.length,matched:matches.length,sourceIds:matches,missing:[...wanted],invalid};
}
