// Append to inspect.js in the destination file. Read only.
async function readPlacement(source, ids) {
  requireFile(config.workspaceFileKey);
  const root = await figma.getNodeByIdAsync(source);
  if (root?.type !== "FRAME") throw Error("缺原稿 Frame");
  let page = root;
  while (page && page.type !== "PAGE") page = page.parent;
  if (!page || page.id !== config.workspacePageId) throw Error("原稿不在团队页");
  if (figma.currentPage.id !== page.id) await figma.setCurrentPageAsync(page);
  figma.skipInvisibleInstanceChildren = false;
  const frame = root.absoluteBoundingBox;
  const box = b => [b.x-frame.x,b.y-frame.y,b.width,b.height];
  async function read(id) {
    const n = await figma.getNodeByIdAsync(id);
    if (!n?.absoluteBoundingBox) throw Error("缺少承载节点 "+id);
    const b = n.absoluteBoundingBox;
    const path = [];
    for (let p=n; p && p!==page; p=p.parent) {
      if (!p.visible || p.opacity===0) throw Error("承载或祖先隐藏 "+p.id);
      if (p===root || p.clipsContent) {
        const c=p.absoluteBoundingBox;
        if (!c || b.x<c.x-0.5 || b.y<c.y-0.5 || b.x+b.width>c.x+c.width+0.5 ||
            b.y+b.height>c.y+c.height+0.5) throw Error("承载被裁切或超出画板 "+id);
      }
      if (p===root) break;
      const parent=p.parent;
      if (!parent || parent===page) throw Error("节点不属于本帧 "+id);
      const index=parent.children.findIndex(t=>t.id===p.id);
      if (index<0) throw Error("缺少父子关系");
      path.unshift(parent.itemReverseZIndex ? parent.children.length-1-index : index);
    }
    const main=n.type==="INSTANCE" ? await n.getMainComponentAsync() : null;
    return {id,box:box(b),path,key:main?.remote ? main.key : null};
  }
  await read(source);
  const item={source,frame:box(frame)};
  for (const role of ["target","base","anchor","mask","host"]) {
    if (ids[role]) item[role]=await read(ids[role]);
  }
  if (!item.target) throw Error("未找到功能承载");
  return item;
}
