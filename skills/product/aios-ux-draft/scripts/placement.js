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
    const out={id,box:box(b),path,key:main?.remote ? main.key : null,name:n.name};
    if (main?.remote) {
      out.family=(main.parent?.type==="COMPONENT_SET"?main.parent:main).name;
      if (/滑[杆条块]|slider/i.test(out.family)) {
        const controls=[n,...n.findAll(t=>t.visible && t.opacity!==0)];
        out.stops=controls.filter(t=>/^档位 [1-9]\d*$/.test(t.name)).length;
        out.events=[...new Set(controls.flatMap(t=>(t.reactions||[]).map(r=>r.trigger?.type)))];
      }
    }
    if(main?.remote && n.componentProperties) {
      const props={};
      for(const [k,v] of Object.entries(n.componentProperties)){
        const label=k.split("#")[0];
        if(Object.hasOwnProperty.call(props,label)) throw Error("公开属性名不唯一 "+label);
        props[label]=v.value;
      }
      out.props=props;
    }
    return out;
  }
  await read(source);
  const item={source,frame:box(frame)};
  let area=root.parent;
  while(area && area.type!=="PAGE"){
    if(area.type==="SECTION"){
      if(/^历史原型|自动播放|演示副本|autoplay/i.test(area.name))throw Error("不能交付演示或历史原型");
      if(/^[A-Z](?:\d{2,}(?:-\d+)*)?(?=\s|·|｜|\/|$)/.test(area.name)||area.name.includes("待关联"))break;
    }
    area=area.parent;
  }
  if(area?.type==="SECTION"){
    item.area={id:area.id,name:area.name};
    item.chain=[];
    for(let a=area;a&&a.type==="SECTION";a=a.parent){
      const row={id:a.id,name:a.name};
      if(a.parent.type==="SECTION"){
        row.siblings=a.parent.children.filter(c=>c.type==="SECTION"&&!/自动播放|演示副本|autoplay/i.test(c.name))
          .map(c=>({name:c.name,x:c.x,width:c.width}));
      }
      item.chain.unshift(row);
    }
    item.roots=page.children.filter(c=>c.type==="SECTION").map(c=>c.name);
  }
  async function snapshot(frameId,nodeId) {
    const owner=await figma.getNodeByIdAsync(frameId), n=await figma.getNodeByIdAsync(nodeId);
    if(!n || owner?.type!=="FRAME" || owner===n) throw Error("缺保留内容");
    let part=n;
    for(;part&&part!==owner;part=part.parent)
      if(part.visible===false||part.opacity===0) throw Error("保留内容已隐藏");
    if(!part) throw Error("保留内容不属于指定画板");
    while(part && part.type!=="PAGE")part=part.parent;
    if(part?.id!==page.id)throw Error("保留内容跨页");
    const strings=[];
    function collect(t){
      if(!t.visible || t.opacity===0)return;
      if(t.type==="TEXT" && t.characters.trim())strings.push(t.characters);
      else for(const c of t.children||[])collect(c);
    }
    collect(n);
    return {source:frameId,id:nodeId,text:strings};
  }
  if(ids.before || ids.after){
    item.before=await snapshot(ids.before.source,ids.before.id);
    item.after=await snapshot(source,ids.after);
  }
  for (const role of ["target","base","anchor","mask","host","entryHost","control"]) {
    if (ids[role]) item[role]=await read(ids[role]);
  }
  if (!item.target) throw Error("未找到功能承载");
  if(item.target.id!==source && !item.target.key){
    const group=await figma.getNodeByIdAsync(item.target.id);
    if(!group || group.type!=="FRAME" || !["VERTICAL","HORIZONTAL"].includes(group.layoutMode) ||
       group.children.length<2 || group.rotation!==0 || group.opacity!==1 ||
       group.itemSpacing<0 || (await group.getInteractionsAsync()).length)
      throw Error("组合必须是无交互的自动布局，至少包含两个库实例");
    const surface=group.getSharedPluginData("dreamsoul.aios","surface");
    if(!surface && (group.cornerRadius!==0 || group.fills.length || group.strokes.length || group.effects.length))
      throw Error("禁止手绘组合表面");
    item.target.parts=[];
    for(const child of group.children){
      if(child.type!=="INSTANCE" || child.layoutPositioning==="ABSOLUTE") throw Error("组合仅接受流式库实例");
      const part=await read(child.id);
      if(!part.key) throw Error("组合项未关联远程实例");
      item.target.parts.push(part);
    }
    item.target.axis=group.layoutMode;
  }
  return item;
}
