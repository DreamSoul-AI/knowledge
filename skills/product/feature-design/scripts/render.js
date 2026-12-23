// Run the compiled program in Figma Design. It never replaces existing nodes.
const page = figma.currentPage;
const key = JSON.stringify([spec.flow, spec.revision]);
const prior = page.children.filter(n => n.getSharedPluginData('feature.design','featureFlow') === key);
if (prior.length) return { status:'inspect_existing', existing:prior.map(n=>n.id), createdNodeIds:[], mutatedNodeIds:[] };
const family = spec.font || 'Noto Sans SC';
const font = style => ({ family, style });
for (const weight of ['Regular','Medium','Bold']) await figma.loadFontAsync(font(weight));
const createdNodeIds = [], targets = new Map(), actions = [];
const base = Math.max(120, ...page.children.map(n=>n.x+n.width+112));
function paint(hex) {
  const channels = [0,2,4].map(i=>parseInt(hex.slice(i,i+2),16)/255);
  return [{type:'SOLID',color:{r:channels[0],g:channels[1],b:channels[2]}}];
}
function frame(parent,name,w,bg,pad,gap,dir='VERTICAL') {
  const f=figma.createFrame();
  createdNodeIds.push(f.id);
  parent.appendChild(f);
  f.name=name;
  f.layoutMode=dir;
  f.resize(w,20);
  f.paddingTop=f.paddingBottom=f.paddingLeft=f.paddingRight=pad;
  f.primaryAxisSizingMode=dir==='HORIZONTAL'?'FIXED':'AUTO';
  f.counterAxisSizingMode=dir==='HORIZONTAL'?'AUTO':'FIXED';
  f.itemSpacing=gap;
  f.fills=bg ? paint(bg) : [];
  f.clipsContent=false;
  return f;
}
function text(parent,name,value,size,weight,color,w) {
  const t=figma.createText();
  createdNodeIds.push(t.id);
  parent.appendChild(t);
  t.name=name;
  t.fontName=font(weight);
  t.fontSize=size;
  t.lineHeight={value:Math.round(size*1.52),unit:'PIXELS'};
  t.fills=paint(color);
  t.characters=value;
  t.resize(w,Math.max(1,t.height));
  t.textAutoResize='HEIGHT';
  return t;
}
const tones={ready:['D9E6FF','264FA2'],waiting:['FFF0CE','925109'],blocked:['FFE2DC','A12D1A'],success:['CCF2E5','106555']};
for (const [i,s] of spec.screens.entries()) {
  const root=frame(page,s.id+' · '+s.title,464,'F6F8FB',0,0);
  root.setSharedPluginData('feature.design','featureFlow',key);
  root.setSharedPluginData('feature.design','featureStep',s.id);
  root.x=base+i*544; root.y=120; root.cornerRadius=20; root.clipsContent=true;
  targets.set(s.id,root);
  const top=frame(root,'Context',464,'14283F',26,12);
  const breadcrumb=frame(top,'Workspace',412,null,0,12,'HORIZONTAL');
  text(breadcrumb,'Project',spec.project,13,'Medium','A8D8E1',316);
  const step=text(breadcrumb,'Step',String(i+1).padStart(2,'0')+'  /  '+String(spec.screens.length).padStart(2,'0'),13,'Medium','C3D5EB',84);
  step.textAlignHorizontal='RIGHT';
  text(top,'Item',spec.item,22,'Bold','FFFFFF',412);
  const main=frame(root,'Details',464,null,26,19);
  const [light,dark]=tones[s.tone];
  const pill=frame(main,'State',180,light,6,0);
  pill.paddingLeft=pill.paddingRight=12;
  const status=text(pill,'Status',s.status,12,'Bold',dark,156);
  status.textAutoResize='WIDTH_AND_HEIGHT';
  pill.counterAxisSizingMode='AUTO'; pill.cornerRadius=18;
  const intro=frame(main,'Current decision',412,null,0,7);
  text(intro,'Title',s.title,23,'Bold','14283F',412);
  text(intro,'Detail',s.detail,15,'Regular','475C70',412);
  const grid=frame(main,'Facts',412,'FFFFFF',16,12);
  grid.cornerRadius=12; grid.strokes=paint('DFE6EE'); grid.strokeWeight=1;
  for (const [j,pair] of s.rows.entries()) {
    const line=frame(grid,'Fact '+(j+1),380,null,0,12,'HORIZONTAL');
    text(line,'Label',pair[0],14,'Regular','567087',96);
    text(line,'Value',pair[1],14,'Medium','182D44',272);
    if(j<s.rows.length-1) {
      const rule=frame(grid,'Separator',380,'E9EDF2',0,0);
      rule.primaryAxisSizingMode='FIXED';rule.resize(380,1);
    }
  }
  text(main,'Note',s.note,13,'Regular','4E6479',412);
  const button=frame(main,'Action · '+s.action,412,'116A65',14,0);
  button.cornerRadius=10;
  const caption=text(button,'Label',s.action,16,'Bold','FFFFFF',384);
  caption.textAlignHorizontal='CENTER';
  actions.push({button,to:s.to});
}
if (targets.size>1) {
  for (const {button,to} of actions) {
    await button.createInteractionAsync({trigger:{type:'ON_CLICK'},actions:[
      {type:'NAVIGATE_TO',destinationId:targets.get(to).id,transition:{type:'INSTANT'}}
    ]});
  }
}
return {status:'created',createdNodeIds,mutatedNodeIds:[],screens:Array.from(targets.values()).map(n=>({id:n.id,name:n.name,width:n.width,height:n.height})),buttons:actions.map(x=>x.button.id)};
