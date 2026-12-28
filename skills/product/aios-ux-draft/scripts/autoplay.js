// Figma use_figma functions. Inject verified config and append one call from autoplay.md.
function ensureDemo(ok, message) {
  if (!ok) throw Error("暂停交付 · " + message);
}

async function demoPage() {
  const key = figma.fileKey || config.activeFileKey;
  ensureDemo(key && key === config.workspaceFileKey && key !== config.sourceFileKey &&
    figma.currentPage.id === config.workspacePageId, "核对团队工作区和当前页");
  // Match inspectAIOS even when called in a fresh Figma session.
  figma.skipInvisibleInstanceChildren = false;
  return figma.currentPage;
}

async function demoFrame(id, page) {
  const frame = await figma.getNodeByIdAsync(id);
  ensureDemo(frame && frame.type === "FRAME" && frame.visible && !frame.locked, "画板不可用 " + id);
  let owner = frame.parent;
  while (owner && owner.type === "SECTION" && owner.visible && !owner.locked) owner = owner.parent;
  ensureDemo(owner === page || (owner && owner.id === page.id), "须使用同页独立画板");
  return frame;
}

// A change detector for layout and interaction readback, not a substitute for visual QA.
async function demoBaseline(sources) {
  const page = await demoPage();
  ensureDemo(new Set(sources).size >= 2, "至少需要两个真实业务状态");
  let hash = 2166136261;
  for (const id of new Set(sources)) {
    const frame = await demoFrame(id, page);
    for (const n of [frame, ...frame.findAll()]) {
      const data = JSON.stringify([n.id, n.parent.id, n.name, n.visible, n.x, n.y, n.width, n.height,
        n.type === "TEXT" ? n.characters : null, n.type === "INSTANCE" ? n.componentProperties : null,
        n.getInteractionsAsync ? await n.getInteractionsAsync() : null]);
      for (let i = 0; i < data.length; i++) hash = Math.imul(hash ^ data.charCodeAt(i), 16777619);
    }
  }
  return {sources, original: (hash >>> 0).toString(16).padStart(8, "0"),
    flows: page.flowStartingPoints.map(p => ({nodeId:p.nodeId, name:p.name}))};
}

// The directory is the Flow start. The share link goes straight to the first timed frame.
function movement(cue, next) {
  if (!next || cue.scene !== next.scene)
    return {type:"DISSOLVE", easing:{type:"EASE_OUT"}, duration:0.35};
  if (next.phase === "press" || cue.phase === "ripple") return {type:"INSTANT"};
  const drag = next.phase === "drag";
  const ripple = next.phase === "ripple";
  return {type:"SMART_ANIMATE", easing:{type:ripple ? "LINEAR" : drag ? "EASE_OUT" : "EASE_IN_AND_OUT"},
    duration:ripple ? 0.39 : drag ? 0.25 : next.phase === "move" ? 0.88 : 0.3};
}

function onlyLayer(root, name) {
  const matches = root.children.filter(n => n.name === name && n.visible && n.opacity > 0);
  ensureDemo(matches.length === 1, "缺少唯一可见图层 " + name);
  return matches[0];
}


async function demoBodyCheck(body,source,records) {
  const page=await demoPage();
  const root=await demoFrame(body.parent.id,page);
  const back=onlyLayer(onlyLayer(root,"自动演示导览"),"返回目录");
  const node=root;
  const inherited=records;
  const owners=new Map();
  async function ownerKey(n) {
    if(!owners.has(n.id)){
      const m=await n.getMainComponentAsync();
      owners.set(n.id,m?.remote?m.key:null);
    }
    return owners.get(n.id);
  }
  // A visual pointer never sends mouse events. Only retain identical library events.
  async function passive(child, body, source, edge) {
    let hidden=false, cursor=child;
    while(cursor && cursor.id!==body.id){
      if(cursor.visible===false) hidden=true;
      cursor=cursor.parent;
    }
    if(!cursor) return false;
    if(!["MOUSE_ENTER","MOUSE_LEAVE","ON_HOVER","ON_CLICK"].includes(edge.trigger.type)
       || !edge.actions.length || !edge.actions.every(a=>["SET_VARIABLE","CHANGE_TO","OPEN_OVERLAY","NONE"].includes(a.type)
         || (a.type==="UNSUPPORTED" && edge.trigger.type==="MOUSE_LEAVE")
         || (hidden && edge.trigger.type==="ON_CLICK" && ["CONDITIONAL","UNSUPPORTED"].includes(a.type)))) return false;
    let owner=child;
    while(owner && owner.id!==body.id && owner.type!=="INSTANCE") owner=owner.parent;
    if(owner?.type!=="INSTANCE" || !(await ownerKey(owner))) return false;
    if(!inherited.has(source.id)){
      const records=new Set();
      for(const n of source.findAll()){
        if(!n.getInteractionsAsync) continue;
        const edges=await n.getInteractionsAsync();
        if(!edges.length) continue;
        let p=n;
        while(p && p.id!==source.id && p.type!=="INSTANCE") p=p.parent;
        const key=p?.type==="INSTANCE"?await ownerKey(p):null;
        if(key) for(const e of edges) records.add(JSON.stringify([key,n.name,e]));
      }
      inherited.set(source.id,records);
    }
    return inherited.get(source.id).has(JSON.stringify([await ownerKey(owner),child.name,edge]));
  }
    for (const child of node.findAll()) {
      if (!child.getInteractionsAsync || child.id === back.id) continue;
      for (const edge of await child.getInteractionsAsync()) {
        const {trigger, actions}=edge;
        if(await passive(child,body,source,edge)) continue;
        ensureDemo(!["AFTER_DELAY","UNSUPPORTED","ON_MEDIA_END","ON_MEDIA_HIT"].includes(trigger.type)
          && actions.every(a => ["CHANGE_TO","NONE"].includes(a.type)), "检查副本内冲突动作 " + child.id);
      }
    }
}

// Run on consecutive slices of the sources/frames arrays. A changed body invalidates its receipt.
async function demoBatch(base,frames,offset,count) {
  const page=await demoPage(), reports=[],records=new Map();
  ensureDemo(Number.isInteger(offset)&&offset>=0&&Number.isInteger(count)&&count>0&&
    frames.length===base.sources.length && offset<frames.length,"核对检查范围");
  for(let i=offset;i<Math.min(offset+count,frames.length);i++){
    const frame=await demoFrame(frames[i],page),body=onlyLayer(frame,"业务画面");
    const source=await demoFrame(base.sources[i],page);
    await demoBodyCheck(body,source,records);
    reports.push({frame:frame.id,source:source.id,body:body.id,original:base.original,stamp:await bodyStamp(body)});
  }
  return reports;
}
async function bodyStamp(body){
  let hash=2166136261;
  for(const n of [body,...body.findAll()]){
    const data=JSON.stringify([n.id,n.parent.id,n.name,n.visible,n.x,n.y,n.width,n.height,
      n.type==="TEXT"?n.characters:null,n.type==="INSTANCE"?n.componentProperties:null,
      n.getInteractionsAsync?await n.getInteractionsAsync():null]);
    for(let j=0;j<data.length;j++) hash=Math.imul(hash^data.charCodeAt(j),16777619);
  }
  return (hash>>>0).toString(16).padStart(8,"0");
}

async function autoplayFlow(base, sectionId, frames, version, menuId, cues, mode = "check", reports = null) {
  const page = await demoPage();
  const section = await figma.getNodeByIdAsync(sectionId);
  const flow = section && section.name;
  const build = mode === "build";
  ensureDemo(build || mode === "check", "未知操作");
  ensureDemo(section && section.type === "SECTION" && section.visible && !section.locked &&
    flow.endsWith(" · 自动播放 · " + version) && version, "核对独立演示分区和版本");
  const all = [menuId, ...frames];
  ensureDemo(frames.length === base.sources.length && new Set(all).size === all.length &&
    all.every(id => !base.sources.includes(id)) && cues.length === frames.length &&
    cues.every(c => Number.isFinite(c.delay) && c.delay > 0 && Number.isInteger(c.scene) &&
      ["state","move","press","ripple","drag"].includes(c.phase)), "核对演示帧、场景和延时");
  const phases = cues.map(c => c.phase);
  ensureDemo(phases.filter(p => p === "state").length >= 2 &&
    (phases.includes("drag") || phases.includes("ripple")) &&
    phases.every((p,i) => (p !== "press" || (phases[i-1] === "move" && ["ripple","drag"].includes(phases[i+1]))) &&
      (p !== "ripple" || phases[i-1] === "press")), "缺少关键状态或模拟操作");
  const menu = await demoFrame(menuId, page);
  const play = onlyLayer(menu, "▶ 自动播放全部");
  ensureDemo(menu.parent.id === sectionId && !(await menu.getInteractionsAsync()).length,
    "目录应与演示同区，停留等待重播");
  const start = {nodeId:menuId, name:flow};
  const before = await demoBaseline(base.sources);
  const prior = new Set(base.flows.map(p => p.nodeId));
  const retained = before.flows.filter(p => prior.has(p.nodeId));
  const related = before.flows.filter(p => p.name === flow || all.includes(p.nodeId));
  const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  ensureDemo(base.original === before.original && same(retained, base.flows) &&
    (build ? related.length === 0 : related.length === 1 && related[0].nodeId === menuId && related[0].name === flow) &&
    !base.flows.some(p => p.name === flow || all.includes(p.nodeId)), "原稿、起点已变或演示重复");
  const nodes = [], clicks = [[play,frames[0]]], points = [];
  const records=new Map();
  if(reports) ensureDemo(Array.isArray(reports)&&reports.length===frames.length,"缺分批检查");
  let scene = 0;
  for (let i = 0; i < frames.length; i++) {
    const node = await demoFrame(frames[i], page);
    const source = await demoFrame(base.sources[i], page);
    const cue = cues[i];
    ensureDemo(cue.scene === scene && scene > 0 || cue.scene === scene+1 && cue.phase === "state",
      "每个场景从业务状态开始，按序连续播放");
    scene = cue.scene;
    ensureDemo(node.parent.id === sectionId && source.parent.id !== sectionId &&
      node.width === source.width && node.height >= source.height, "分区或画板尺寸有误");
    const guide = onlyLayer(node,"自动演示导览");
    const pointer = onlyLayer(node,"指针");
    const back = onlyLayer(guide,"返回目录");
    const body = onlyLayer(node,"业务画面");
    if(body.getSharedPluginData) {
      const t01 = [body,...body.children].some(n=>n.type==="FRAME" &&
        n.getSharedPluginData?.("dreamsoul.aios","template")==="T01.v1");
      ensureDemo(body.x===0 && body.y+source.height===node.height &&
        (body.y===guide.height || (!t01 && body.y===0)), "导览不能遮挡工作台或裁切产品画面");
    }
    ensureDemo(node.children.length === 3 && body.type === "FRAME" && body.width === source.width &&
      body.height === source.height && guide.width === node.width && guide.y === 0 &&
      guide.findAll(n => n.type === "TEXT" && n.visible && n.characters.trim()).length >= 4,
      "核对原稿副本、顶部场景编号、标题、动作和进度");
    onlyLayer(guide,"进度");
    points.push([pointer.x,pointer.y]);
    clicks.push([back,menuId]);
    if (build) ensureDemo(!(await node.getInteractionsAsync()).length, "只可连接无根交互的新副本");
    if(!reports) await demoBodyCheck(body,source,records);
    else {
      const receipt=reports[i];
      ensureDemo(receipt?.frame===node.id && receipt.body===body.id && receipt.source===source.id &&
        receipt.original===base.original && receipt.stamp===await bodyStamp(body),"副本已变，请重新分批检查");
      for(const child of [guide,pointer,...guide.findAll(),...pointer.findAll()]){
        if (!child.getInteractionsAsync || child.id===back.id) continue;
        ensureDemo(!(await child.getInteractionsAsync()).length,"导览或指针有额外交互");
      }
    }
    nodes.push(node);
  }
  ensureDemo(cues[cues.length-1].phase === "state" && cues[cues.length-1].delay >= 1 &&
    cues.some((c,i) => ["move","drag"].includes(c.phase) && !same(points[i-1],points[i])),
    "需要实际指针移动及可读的结果状态");
  for (const [button,target] of clicks) {
    const edges = await button.getInteractionsAsync();
    ensureDemo(build ? !edges.length : edges.length === 1 && edges[0].trigger.type === "ON_CLICK" &&
      edges[0].actions.length === 1 && edges[0].actions[0].type === "NAVIGATE_TO" &&
      edges[0].actions[0].destinationId === target, "核对自动播放全部或返回目录");
  }
  if (build) {
    for (const [button,target] of clicks)
      await button.createInteractionAsync({trigger:{type:"ON_CLICK"}, actions:[{type:"NAVIGATE_TO",
        destinationId:target, transition:{type:"INSTANT"}}]});
    for (let i = 0; i < frames.length; i++) {
      await nodes[i].createInteractionAsync({trigger:{type:"AFTER_DELAY", delay:cues[i].delay},
        actions:[{type:"NAVIGATE_TO", destinationId:frames[i+1] || menuId,
          transition:movement(cues[i],cues[i+1])}]});
    }
    const check = await demoBaseline(base.sources);
    const others = check.flows.filter(p => p.nodeId !== start.nodeId);
    ensureDemo(check.original === before.original && same(others, before.flows) &&
      check.flows.length <= others.length + 1, "原稿或既有 Flow 发生变化，不得覆盖");
    page.flowStartingPoints = [...page.flowStartingPoints.filter(p => p.nodeId !== start.nodeId), start];
    if(reports) return {pendingReadback:true,flow};
    return await autoplayFlow(base, sectionId, frames, version, menuId, cues);
  }
  const steps = [];
  for (let i = 0; i < nodes.length; i++) {
    const edges = await nodes[i].getInteractionsAsync();
    const e = edges[0], cue = cues[i], expected = movement(cue,cues[i+1]);
    const target = frames[i+1] || menuId;
    ensureDemo(edges.length === 1 && e.trigger.type === "AFTER_DELAY" &&
      Math.abs(e.trigger.delay - cue.delay) < 0.001 && e.actions.length === 1 &&
      e.actions[0].type === "NAVIGATE_TO" && e.actions[0].destinationId === target,
      "计时或目标不符 " + frames[i]);
    const t = e.actions[0].transition;
    ensureDemo(t.type === expected.type && (t.type === "INSTANT" ||
      t.easing.type === expected.easing.type && Math.abs(t.duration - expected.duration) < 0.001),
      "核对过渡效果 " + frames[i]);
    steps.push({id:frames[i], source:base.sources[i], scene:cue.scene, phase:cue.phase,
      next:target, delay:e.trigger.delay, transition:t.type, duration:t.duration || 0});
  }
  return {file:config.workspaceFileKey, page:page.id, version, flow, section:sectionId, menu:menuId,
    original:before.original, demo:(await demoBaseline(all)).original, steps};
}
