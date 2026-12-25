// Figma use_figma functions. Inject verified config and append one call from autoplay.md.
function ensureDemo(ok, message) {
  if (!ok) throw Error("暂停交付 · " + message);
}

async function demoPage() {
  const key = figma.fileKey || config.activeFileKey;
  ensureDemo(key && key === config.workspaceFileKey && key !== config.sourceFileKey &&
    figma.currentPage.id === config.workspacePageId, "核对团队工作区和当前页");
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

async function autoplayFlow(base, sectionId, frames, version, delays, mode = "check") {
  const page = await demoPage();
  const section = await figma.getNodeByIdAsync(sectionId);
  const flow = section && section.name;
  const build = mode === "build";
  ensureDemo(build || mode === "check", "未知操作");
  ensureDemo(section && section.type === "SECTION" && section.visible && !section.locked &&
    flow.endsWith(" · 自动播放 · " + version) && version, "核对独立演示分区和版本");
  ensureDemo(frames.length === base.sources.length && new Set(frames).size === frames.length &&
    frames.every(id => !base.sources.includes(id)) && delays.length === frames.length - 1 &&
    delays.every(n => Number.isFinite(n) && n > 0), "演示帧、原稿或延时不符合要求");
  const start = {nodeId:frames[0], name:flow};
  const before = await demoBaseline(base.sources);
  const hasStart = p => p.nodeId === start.nodeId && p.name === start.name;
  const prior = new Set(base.flows.map(p => p.nodeId));
  const retained = before.flows.filter(p => prior.has(p.nodeId));
  const related = before.flows.filter(p => p.name === flow || frames.includes(p.nodeId));
  const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  ensureDemo(base.original === before.original && same(retained, base.flows) &&
    (build ? related.length === 0 : related.length === 1 && hasStart(related[0])) &&
    !base.flows.some(p => p.name === flow || frames.includes(p.nodeId)), "原稿、起点已变或演示重复");
  const nodes = [];
  for (let i = 0; i < frames.length; i++) {
    const node = await demoFrame(frames[i], page);
    const source = await demoFrame(base.sources[i], page);
    ensureDemo(node.parent.id === sectionId && source.parent.id !== sectionId &&
      node.width === source.width && node.height === source.height, "分区或画板尺寸有误");
    if (build) ensureDemo(!(await node.getInteractionsAsync()).length, "只可连接无根交互的新副本");
    for (const child of node.findAll()) {
      if (!child.getInteractionsAsync) continue;
      for (const {trigger, actions} of await child.getInteractionsAsync()) {
        ensureDemo(!["AFTER_DELAY","UNSUPPORTED","ON_MEDIA_END","ON_MEDIA_HIT"].includes(trigger.type)
          && actions.every(a => ["CHANGE_TO","NONE"].includes(a.type)), "检查副本内冲突动作 " + child.id);
      }
    }
    nodes.push(node);
  }
  if (build) {
    for (let i = 0; i < delays.length; i++) {
      await nodes[i].createInteractionAsync({trigger:{type:"AFTER_DELAY", delay:delays[i]},
        actions:[{type:"NAVIGATE_TO", destinationId:frames[i+1], transition:{type:"INSTANT"}}]});
    }
    const check = await demoBaseline(base.sources);
    // Some editors insert a default start when the first edge is added.
    const others = check.flows.filter(p => p.nodeId !== start.nodeId);
    ensureDemo(check.original === before.original && same(others, before.flows) &&
      check.flows.length <= others.length + 1, "原稿或既有 Flow 发生变化，不得覆盖");
    page.flowStartingPoints = [...page.flowStartingPoints.filter(p => p.nodeId !== start.nodeId), start];
    return await autoplayFlow(base, sectionId, frames, version, delays);
  }
  const steps = [];
  for (let i = 0; i < nodes.length; i++) {
    const edges = await nodes[i].getInteractionsAsync();
    const step = {id:frames[i], source:base.sources[i]};
    if (i === nodes.length - 1) {
      ensureDemo(!edges.length, "结果页必须停留");
    } else {
      const e = edges[0];
      ensureDemo(edges.length === 1 && e.trigger.type === "AFTER_DELAY" &&
        Math.abs(e.trigger.delay - delays[i]) < 0.001 && e.actions.length === 1 &&
        e.actions[0].type === "NAVIGATE_TO" && e.actions[0].destinationId === frames[i+1] &&
        e.actions[0].transition.type === "INSTANT", "计时或目标不符 " + step.id);
      step.delay = e.trigger.delay;
      step.next = e.actions[0].destinationId;
    }
    steps.push(step);
  }
  return {file:config.workspaceFileKey, page:page.id, version, flow, section:sectionId,
    original:before.original, demo:(await demoBaseline(frames)).original, steps};
}
