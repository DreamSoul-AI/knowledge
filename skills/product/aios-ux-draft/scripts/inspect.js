// Pass the verified Figma fields only. See references/template.md.
function requireFile(expected) {
  const actual = figma.fileKey || config.activeFileKey;
  if (!expected || !actual || actual !== expected ||
      !config.workspacePageId || !config.sourcePageId ||
      config.workspaceFileKey === config.sourceFileKey) throw Error("Verify Figma file and page bindings");
}
async function inspectAIOS(id, profile, offset = 0) {
  requireFile(config.workspaceFileKey);
  const root = await figma.getNodeByIdAsync(id);
  if (root?.type !== "FRAME" || !["T01","other","scene"].includes(profile)) throw Error("Specify one screen frame and profile");
  let page = root;
  while (page && page.type !== "PAGE") page = page.parent;
  if (page?.id !== config.workspacePageId) throw Error("No parent page");
  if (figma.currentPage.id !== page.id) await figma.setCurrentPageAsync(page);
  figma.skipInvisibleInstanceChildren = false;
  const issues = [], review = [], byKey = new Map();
  const problem = (n, reason) => issues.push([n.id,reason]);
  const all = root.findAllWithCriteria({types:["INSTANCE"]});
  if (!all.length) problem(root,"无库实例");
  const direct = new Map(), leftComposers=new Set();
  for (const inst of all) {
    const main = await inst.getMainComponentAsync();
    if (!main?.remote || !main.key) { problem(inst,"本地或无法追溯"); continue; }
    if (!byKey.has(main.key)) byKey.set(main.key,[]);
    byKey.get(main.key).push(inst.id);
    direct.set(inst.id,main.key);
    if(main.parent?.type==="COMPONENT_SET" && main.parent.name==="aios/模型与会话/消息输入 · 左侧选模" &&
       main.width===760 && main.height===120 && /^状态=(空白|可发送|执行中|取消请求中|禁用)$/.test(main.name))
      leftComposers.add(main.key);
  }
  async function surface(n,key) {
    const m=await figma.importComponentByKeyAsync(key);
    if(!m?.remote || m.key!==key || !m.name.startsWith("aios/") || !/菜单|Menu/.test(m.name) ||
       !["HORIZONTAL","VERTICAL"].includes(n.layoutMode) || n.children.length<2 ||
       !n.children.every(t=>t.type==="INSTANCE" && t.visible && direct.has(t.id)) ||
       n.opacity!==1 || n.rotation!==0 || n.itemSpacing<0) return false;
    for(const field of ["fills","strokes","strokeWeight","strokeAlign","cornerRadius","effects",
                         "paddingTop","paddingLeft","paddingBottom","paddingRight"])
      if(JSON.stringify(n[field])!==JSON.stringify(m[field])) return false;
    if(!byKey.has(key)) byKey.set(key,[]);
    review.push([n.id,"核实同类菜单布局",key]);
    return true;
  }
  // Figma carries the menu foreground into an exposed icon swap.
  async function slotInk(inst, main, id) {
    if (!main?.remote || !main.name?.startsWith("aios/") || !main.name.endsWith("/带图标菜单项")) return false;
    const node=await figma.getNodeByIdAsync(id);
    if(node?.type!=="VECTOR" || node.fills?.length!==1) return false;
    let slot=node.parent;
    while(slot && slot.id!==inst.id && slot.type!=="INSTANCE") slot=slot.parent;
    if(!slot || slot.parent?.id!==inst.id) return false;
    const prop=inst.componentProperties[slot.componentPropertyReferences?.mainComponent];
    const icon=await slot.getMainComponentAsync();
    if(prop?.type!=="INSTANCE_SWAP" || !icon?.remote || prop.value!==icon.id) return false;
    const labels=main.children.filter(c=>c.type==="TEXT");
    const ink=labels[0]?.fills?.[0], v=node.fills[0];
    return labels.length===1 && ink?.type==="SOLID" && v.type==="SOLID" &&
      v.visible===ink.visible && v.opacity===ink.opacity && v.blendMode===ink.blendMode &&
      JSON.stringify(v.color)===JSON.stringify(ink.color);
  }
  async function outer(n) {
    if(n.type==="INSTANCE") {
      const overrides = n.overrides.flatMap(o=>o.overriddenFields.filter(f=>!["name","width","height"].includes(f)));
      if(overrides.length) review.push([n.id,"核对是否仅公开属性",Array.from(new Set(overrides))]);
      const style=overrides.filter(f=>/^(fills|strokes|strokeWeight|cornerRadius|effects|fontName|fontSize|letterSpacing|lineHeight|textStyleId|fillStyleId|strokeStyleId|effectStyleId|paddingLeft|paddingRight|paddingTop|paddingBottom|itemSpacing|blendMode)$/.test(f));
      const main = await n.getMainComponentAsync();
      if(style.length) {
        for(const change of n.overrides){
          const fields=change.overriddenFields.filter(k=>style.includes(k));
          if(!fields.length) continue;
          if(fields.length===1 && fields[0]==="fills" && await slotInk(n,main,change.id))
            review.push([change.id,"核对公开图标槽与菜单前景一致"]);
          else problem(n,"实例样式被覆盖 "+fields.join(","));
        }
      }
      if(n.rotation!==0 || !main?.remote || n.opacity!==main.opacity || overrides.includes("opacity"))
        problem(n,"实例旋转或不透明度异常");
      else if(n.opacity!==1) review.push([n.id,"核对母件原生透明度",main.key,main.opacity]);
      return;
    }
    if(["COMPONENT","COMPONENT_SET"].includes(n.type)) problem(n,"画板中含母组件");
    const wired = n.getInteractionsAsync && (await n.getInteractionsAsync()).length;
    if(n.type==="TEXT") {
      if(wired) problem(n,"独立文字存在交互");
      else review.push([n.id,"核实独立文案",n.name.slice(0,35)]);
      return;
    }
    if(n.type!=="FRAME") problem(n,"实例外的图形或非布局节点，需核实");
    else if(n.getSharedPluginData?.("dreamsoul.aios","surface")){
      if(wired || !await surface(n,n.getSharedPluginData("dreamsoul.aios","surface"))) problem(n,"组合表面或子项与发布库不符");
    }
    else if(n!==root && (wired || n.fills?.some?.(f=>f.visible!==false && f.type==="IMAGE") || n.strokes?.length || n.cornerRadius!==0 || n.effects?.length)) problem(n,"核对疑似自绘控件或截图");
    else if(n!==root) review.push([n.id,"布局",n.name.slice(0,35)]);
    for(const child of n.children||[]) await outer(child);
  }
  await outer(root);
  const isT = root.getSharedPluginData("dreamsoul.aios","template")==="T01.v1";
  if (isT && profile!=="T01") problem(root,"禁止跳过 T01 校验");
  const nested=root.children.filter(n=>n.type==="FRAME"&&n.getSharedPluginData?.("dreamsoul.aios","template")==="T01.v1");
  if(nested.length && profile!=="scene") problem(root,"禁止跳过嵌套 T01 校验");
  if(profile==="scene"){
    const base=nested[0];
    if(nested.length!==1 || base!==root.children[0] || base.x!==0 || base.y!==0 ||
       base.width!==root.width || base.height!==root.height) problem(root,"缺完整 T01 底稿");
    else {
      const checked=await inspectAIOS(base.id,"T01");
      if(checked.issues) problem(base,"T01 未通过 "+JSON.stringify(checked.exceptions.slice(0,2)));
    }
  }
  if(profile==="T01") {
    if(!isT) problem(root,"未找到模板版本标记");
    if (root.getSharedPluginData("dreamsoul.aios","origin") !== config.templateId) problem(root,"模板来源不符");
    const allowed = i => {
      const key = config.t01Keys?.[i];
      if(!key) throw Error("Missing T01 key");
      // The additional family is still subject to verifySource for every key.
      return [key,...(config.variantKeys?.[i] || []),...(i===3 ? leftComposers : [])];
    };
    const slots = [
      ["1","桌面菜单栏",0,32,1440,34,allowed(1)],
      ["2.0","主导航",0,66,56,883,allowed(4)],
      ["2.1","项目与会话",56,66,240,883,allowed(0)],
      ["2.2.0","会话顶栏",296,67,1144,44,allowed(2)],
      ["2.2.2","消息输入",488,811,760,120,allowed(3)]
    ];
    const get = path => path.split(".").reduce((n,i)=>n?.children?.[Number(i)],root);
    function check(n, label, x,y,w,h) {
      if (!n || !n.visible || n.opacity!==1 || n.rotation!==0) {problem(n||root,label+" 隐藏或缺失");return;}
      const a=n.absoluteBoundingBox, b=root.absoluteBoundingBox;
      if (!a || !b || [a.x-b.x-x,a.y-b.y-y,a.width-w,a.height-h].some(d=>Math.abs(d)>0.5)) problem(n,label+" 尺寸或位置偏离");
    }
    check(root,"画板",0,0,1440,949);
    for(const [path,label,x,y,w,h,keys] of slots){
      const n=get(path);
      if(!n || n.type!=="INSTANCE" || !keys.includes(direct.get(n.id))) problem(n||root,label+" 缺失或来源不符");
      check(n,label,x,y,w,h);
    }
    for(const [path,count] of [["",3],["0",1],["2",3],["2.2",3]]) {
      const box=path?get(path):root;
      if(box?.type!=="FRAME" || box.children.length!==count || !box.visible || box.opacity!==1) problem(box||root,"模板容器改变 "+path);
    }
    if(get("0.0")?.type!=="TEXT") problem(root,"标题栏结构改变");
    check(get("2.2.1"),"业务内容区",296,111,1144,700);
  }
  const keys=Array.from(byKey.keys()).sort();
  return {id,profile,total:all.length,distinct:keys.length,issues:issues.length,review:review.length,
    keyBatch:keys.slice(offset,offset+64),exceptions:issues.slice(offset,offset+64),
    toReview:review.slice(offset,offset+64),more:Math.max(issues.length,review.length,keys.length)>offset+64,
    status:issues.length?"BLOCK":"CHECK_SOURCE_AND_VISUAL"};
}
