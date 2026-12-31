// Pass the verified Figma fields only. See references/template.md.
function requireFile(expected) {
  const actual = figma.fileKey || config.activeFileKey;
  if (!expected || !actual || actual !== expected ||
      !config.workspacePageId || !config.sourcePageId ||
      config.workspaceFileKey === config.sourceFileKey) throw Error("Verify Figma file and page bindings");
}
const t01Keys = config.t01Keys;
if (!Array.isArray(t01Keys) || t01Keys.length !== 5 || new Set(t01Keys).size !== 5 ||
    t01Keys.some(k => typeof k !== "string" || !k.trim()) ||
    !config.templateId || !config.templateSectionId) throw Error("Check T01 bindings");
async function readT01(proof = []) {
  requireFile(config.sourceFileKey);
  const page=await figma.getNodeByIdAsync(config.sourcePageId);
  if(page?.type!=="PAGE" || page.name!=="AIOS 元件库") throw Error("Use the DreamSoul source library");
  await figma.setCurrentPageAsync(page);
  const f=await figma.getNodeByIdAsync(config.templateId);
  if(f?.parent?.id!==config.templateSectionId || f.parent.parent.id!==page.id ||
     f.getSharedPluginData("dreamsoul.aios","template")!=="T01.v1") throw Error("T01 version changed");
  const slots=[], labels=[];
  async function visit(n) {
    if(!n.visible || n.opacity!==1 || n.rotation!==0) throw Error("Changed layer "+n.id);
    const a=n.absoluteBoundingBox, b=f.absoluteBoundingBox;
    const box=[a.x-b.x,a.y-b.y,a.width,a.height];
    if(n.type==="INSTANCE") {
      const m=await n.getMainComponentAsync();
      if(!m || m.remote || !t01Keys.includes(m.key)) throw Error("Unexpected source "+n.id);
      const family=m.parent.type==="COMPONENT_SET"?m.parent:m;
      const state=await family.getPublishStatusAsync();
      const verified=state==="CHANGED" && proof.some(p=>p.remote===true && p.key===m.key &&
        p.family===family.key && p.file===config.workspaceFileKey && p.name===family.name &&
        p.variant===m.name && p.width===m.width && p.height===m.height);
      if(!family.name.startsWith("aios/") || (state!=="CURRENT" && !verified)) throw Error("Check publication "+family.id);
      slots.push([m.key,...box]);
      return;
    }
    if(n.type==="TEXT"){labels.push(n.characters);return}
    if(n.type!=="FRAME") throw Error("Unexpected layer "+n.id);
    for(const c of n.children) await visit(c);
  }
  await visit(f);
  const manifest={source:f.id,version:"T01.v1",size:[f.width,f.height],slots,labels};
  checkT01(manifest);
  return manifest;
}

function checkT01(m) {
  const expected=[[1,0,32,1440,34],[4,0,66,56,883],[0,56,66,240,883],[2,296,67,1144,44],[3,488,811,760,120]]
    .map(([i,...box])=>[t01Keys[i],...box]);
  if(m?.version!=="T01.v1" || m.source!==config.templateId || String(m.size)!=="1440,949" ||
    JSON.stringify(m.slots)!==JSON.stringify(expected) || m.labels.length!==2) throw Error("Source differs from T01.v1; review before drafting");
}

async function placeT01(manifest, ticket, name, x, y) {
  const sectionId=ticket?.section;
  if(!sectionId || ticket.file!==config.workspaceFileKey || ticket.page!==config.workspacePageId ||
      !ticket.placed?.some(pair=>pair[0]===sectionId) || !(name?.startsWith(ticket.feature+".") || name?.startsWith(ticket.feature+" ")))
    throw Error("先定位本次功能区，再写入首帧");
  requireFile(config.workspaceFileKey);
  checkT01(manifest);
  const sec=await figma.getNodeByIdAsync(sectionId);
  if(sec?.type!=="SECTION" || sec.locked || !sec.visible || !name?.trim() || ![x,y].every(Number.isFinite)) throw Error("Check target section and coordinates");
  let p=sec;
  while(p && p.type!=="PAGE") p=p.parent;
  if(!p || p.id!==config.workspacePageId) throw Error("Use AIOS Workspace team design page only");
  await figma.setCurrentPageAsync(p);
  function checkSpace(){
    checkTicket(ticket);
    if(draftOwner({parent:sec})!==sectionId)throw Error("先核对本次原稿所属功能区");
    if(x<0||y<0||x+1440>sec.width||y+949>sec.height ||
       sec.children.some(c=>c.name===name || (c.x<x+1440&&c.x+c.width>x&&c.y<y+949&&c.y+c.height>y)))
      throw Error("Duplicate or insufficient space. Recheck the destination.");
  }
  checkSpace();
  const roles=["项目与会话","桌面菜单栏","会话顶栏","消息输入","主导航"];
  const keys=[];
  for(const k of t01Keys){
    const c=await figma.importComponentByKeyAsync(k);
    if(!c.remote||c.key!==k) throw Error("Cannot verify remote "+k);
    keys.push(c);
  }
  const font=style=>({family:"Noto Sans SC",style});
  for(const s of ["Bold","Medium"]) await figma.loadFontAsync(font(s));
  checkSpace();
  const ids=[],take=n=>{ids.push(n.id);return n};
  const paint=h=>[{type:'SOLID',color:{r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255}}];
  let template;
  try {
    function frame(pa,name,x,y,w,h,mode='NONE',color=null){let f=take(mode==='NONE'?figma.createFrame():figma.createAutoLayout());pa.appendChild(f);f.name=name;f.layoutMode=mode;if(mode!=='NONE'){f.primaryAxisSizingMode='FIXED';f.counterAxisSizingMode='FIXED';f.itemSpacing=0}f.resize(w,h);f.x=x;f.y=y;f.clipsContent=false;f.fills=color?paint(color):[];return f}
    function tx(pa,str,x,y,sz,style,clr,line,link){let t=take(figma.createText());pa.appendChild(t);t.fontName=font(style);t.fontSize=sz;t.characters=str;t.name=str;t.textAutoResize='WIDTH_AND_HEIGHT';if(line)t.lineHeight={unit:'PIXELS',value:line};t.x=x;t.y=y;if(link){t.hyperlink={type:'URL',value:link};t.textDecoration='UNDERLINE'}t.fills=paint(clr);return t}
    template=frame(sec,name,x,y,1440,949,'VERTICAL','#FFFFFF');template.clipsContent=true;template.setSharedPluginData('dreamsoul.aios','origin',manifest.source);template.setSharedPluginData('dreamsoul.aios','template','T01.v1');
    const chrome=frame(template,'窗口标题 · 系统按钮留空',0,0,1440,32);
    tx(chrome,manifest.labels[0],86,8,13,'Bold','#565656',16);
    function inst(parent,i){let c=take(keys[i].createInstance());parent.appendChild(c);c.name=roles[i];return c}
    const strip=inst(template,1);
    const body=frame(template,'工作台',0,66,1440,883,'HORIZONTAL','#ECF1F5');
    const nav=inst(body,4),side=inst(body,0);
    const main=frame(body,'工作区',296,0,1144,883,'VERTICAL','#FFFFFF');main.paddingTop=1;main.paddingBottom=18;main.itemSpacing=0;main.counterAxisAlignItems='CENTER';
    const header=inst(main,2);header.layoutSizingHorizontal='FILL';const fields=Object.keys(header.componentProperties).filter(k=>k.split('#')[0]==='会话标题');
    if(fields.length!==1 || header.componentProperties[fields[0]].type!=='TEXT') throw Error('Check header title property');
    header.setProperties({[fields[0]]:'新对话'});
    const center=frame(main,'内容区 · 替换此处',0,45,1144,700,'VERTICAL');center.primaryAxisAlignItems='CENTER';center.counterAxisAlignItems='CENTER';
    const heading=tx(center,manifest.labels[1],0,0,25,'Medium','#1F1F1F',30);heading.letterSpacing={unit:'PIXELS',value:-0.5};
    center.paddingBottom=12;
    const input=inst(main,3);
    return {createdNodeIds:ids,mutatedNodeIds:[sec.id],frame:template.id,content:center.id};
  } catch(err) {
    if(template && !template.removed) template.remove();
    throw err;
  }
}
