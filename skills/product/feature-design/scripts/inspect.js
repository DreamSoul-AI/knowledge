// Read the current page without changing user content.
const key=JSON.stringify([spec.flow,spec.revision]);
const roots=figma.currentPage.children.filter(n=>n.getSharedPluginData('feature.design','featureFlow')===key);
const errors=[],details=[];
if(roots.length!==spec.screens.length)errors.push('Unexpected screen count');
for(const s of spec.screens){
  const matches=roots.filter(n=>n.getSharedPluginData('feature.design','featureStep')===s.id);
  if(matches.length!==1){errors.push(s.id+' missing or duplicated');continue;}
  const root=matches[0];
  const step = String(spec.screens.indexOf(s)+1).padStart(2,'0')+'  /  '+String(spec.screens.length).padStart(2,'0');
  const expected = [
    ['Workspace','Project',spec.project], ['Workspace','Step',step], ['Context','Item',spec.item],
    ['State','Status',s.status], ['Current decision','Title',s.title], ['Current decision','Detail',s.detail],
    ...s.rows.flatMap(([label,value],i)=>[['Fact '+(i+1),'Label',label],['Fact '+(i+1),'Value',value]]),
    ['Details','Note',s.note], ['Action · '+s.action,'Label',s.action]
  ];
  const fields=root.findAll(n=>n.type==='TEXT');
  if(fields.length!==expected.length)errors.push(s.id+' unexpected text count');
  for(const [parent,field,value] of expected){
    const nodes=fields.filter(n=>n.name===field && n.parent.name===parent);
    if(nodes.length!==1||nodes[0].characters!==value)errors.push(s.id+' check '+parent+' / '+field);
  }
  const buttons=root.findAll(n=>n.name==='Action · '+s.action);
  const dest=roots.find(n=>n.getSharedPluginData('feature.design','featureStep')===s.to);
  const events=buttons.length===1 ? await buttons[0].getInteractionsAsync():[];
  const links=events.filter(e=>e.trigger?.type==='ON_CLICK').flatMap(e=>e.actions || []).filter(a=>a.type==='NAVIGATE_TO');
  const validAction=spec.screens.length===1 ? events.length===0 :
    Boolean(dest && events.length===1 && events[0].trigger?.type==='ON_CLICK' &&
      events[0].actions?.length===1 && events[0].actions[0].type==='NAVIGATE_TO' &&
      events[0].actions[0].destinationId===dest.id);
  if(buttons.length!==1 || !validAction)errors.push(s.id+' invalid action');
  // The sample models only this navigation button. Check every carrier in
  // its frame scope so an extra root/child interaction cannot escape audit.
  for(const n of [root, ...root.findAll(n=>true)]){
    if(buttons.length===1 && n.id===buttons[0].id)continue;
    const extra=typeof n.getInteractionsAsync==='function' ? await n.getInteractionsAsync() :
      (Array.isArray(n.reactions) ? n.reactions : []);
    if(extra.length)errors.push(s.id+' unexpected interaction '+n.id);
  }
  for(const n of root.findAll(n=>true)){
    if(n.width<=0||n.height<=0||n.x<-.5||n.y<-.5||n.x+n.width>n.parent.width+.5||n.y+n.height>n.parent.height+.5)errors.push('Check bounds '+n.id);
  }
  details.push({step:s.id,id:root.id,destination:links.map(l=>l.destinationId),width:root.width,height:root.height});
}
return {pass:!errors.length,details,errors};
