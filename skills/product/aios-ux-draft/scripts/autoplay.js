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
