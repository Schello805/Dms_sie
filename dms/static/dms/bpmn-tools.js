/* Pure diagram helpers, shared by the browser and offline regression tests. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.BpmnTools=api;})(globalThis,()=>{
 'use strict';
 const linkIds=element=>{
  const result={};
  for(const doc of element.businessObject&&element.businessObject.documentation||[]){const match=/^IMS-(PROCESS|DOCUMENT)-ID:(\d+)$/.exec(doc.text||'');if(match)result[match[1]]=match[2];}
  return result;
 };
 const documentIds=element=>[...new Set((element.businessObject?.documentation||[]).map(doc=>/^IMS-DOCUMENT-ID:(\d+)$/.exec(doc.text||'')?.[1]).filter(Boolean))];
 const description=element=>(element.businessObject?.documentation||[]).filter(doc=>!/^IMS-(PROCESS|DOCUMENT)-ID:/.test(doc.text||'')).map(doc=>doc.textFormat==='text/html'?(doc.text||'').replace(/<[^>]*>/g,' '):doc.text||'').join('\n');
 const issues=(elements,processes,documents,{landscape=false}={})=>{
  const result=[],p=new Set(processes.filter(item=>item.available!==false).map(item=>String(item.id)));
  const edges=elements.filter(e=>e.type==='bpmn:SequenceFlow');
  for(const element of elements){
   if(element.labelTarget||!element.businessObject)continue;
   const name=element.businessObject.name||element.id;
   const add=text=>result.push({id:element.id,text:name+': '+text});
   const ids=linkIds(element);
   if(ids.PROCESS&&!p.has(ids.PROCESS))add('Unterprozess nicht zugänglich oder nicht vorhanden.');
   for(const id of documentIds(element))if(!documents.some(doc=>String(doc.id)===id&&doc.available!==false))add('Dokument '+(documents.find(doc=>String(doc.id)===id)?.title||id)+' nicht freigegeben, nicht zugänglich oder nicht vorhanden.');
   const node=/^bpmn:.*(?:Task|Activity|Event|Gateway|SubProcess)$/.test(element.type);
   if(node&&!landscape&&!edges.some(e=>e.source===element||e.target===element)&&!(element.type==='bpmn:CallActivity'&&elements.some(e=>e.type==='bpmn:Association'&&(e.source===element||e.target===element))))add('Keine Ablaufverbindung.');
   if(element.type==='bpmn:ExclusiveGateway'||element.type==='bpmn:InclusiveGateway'){
    const outgoing=edges.filter(e=>e.source===element);
    if(outgoing.length>1)for(const edge of outgoing)if(!(edge.businessObject.name||'').trim()&&element.businessObject.default!==edge.businessObject)result.push({id:edge.id,text:name+': Ausgang ohne Beschriftung.'});
   }
  }
  return result;
 };
 const searchable=(element,processes,documents)=>{
  const ids=linkIds(element);
  return [element.businessObject&&element.businessObject.name,processes.find(p=>String(p.id)===ids.PROCESS)?.title,...documents.filter(d=>documentIds(element).includes(String(d.id))).map(d=>d.title)].filter(Boolean).join(' ').toLocaleLowerCase('de');
 };
 // Rank directed components after removing DFS back edges. Rework loops remain loops.
 const verticalLayout=elements=>{
  const shapes=elements.filter(e=>!e.waypoints&&!e.labelTarget&&!e.host&&e.parent),byId=new Map(shapes.map(e=>[e.id,e]));
  const edges=elements.filter(e=>['bpmn:SequenceFlow','bpmn:Association'].includes(e.type)&&byId.has(e.source?.id)&&byId.has(e.target?.id));
  const outgoing=id=>edges.filter(e=>e.source.id===id),seen=new Set(),active=new Set(),forward=[];
  const visit=id=>{if(seen.has(id))return;seen.add(id);active.add(id);for(const edge of outgoing(id)){if(!active.has(edge.target.id)){forward.push(edge);visit(edge.target.id);}}active.delete(id);};
  [...shapes].sort((a,b)=>(a.type==='bpmn:StartEvent'?-1:0)-(b.type==='bpmn:StartEvent'?-1:0)||(a.y||0)-(b.y||0)||(a.x||0)-(b.x||0)).forEach(e=>visit(e.id));
  const rank=new Map(shapes.map(e=>[e.id,0])),degree=new Map(shapes.map(e=>[e.id,forward.filter(f=>f.target===e).length]));
  const queue=shapes.filter(e=>degree.get(e.id)===0);
  for(let i=0;i<queue.length;i++)for(const edge of forward.filter(f=>f.source===queue[i])){const id=edge.target.id;rank.set(id,Math.max(rank.get(id),rank.get(edge.source.id)+1));degree.set(id,degree.get(id)-1);if(!degree.get(id))queue.push(edge.target);}
  const isolated=shapes.filter(shape=>!edges.some(edge=>edge.source===shape||edge.target===shape));
  const placed=new Set(),result=[];let column=isolated.length?160+Math.max(...isolated.map(shape=>shape.width)):60,loose=0;
  for(const shape of shapes){
   if(placed.has(shape.id))continue;
   const component=[],pending=[shape];placed.add(shape.id);
   for(let i=0;i<pending.length;i++){const item=pending[i];component.push(item);for(const edge of edges.filter(e=>e.source===item||e.target===item)){const next=edge.source===item?edge.target:edge.source;if(!placed.has(next.id)){placed.add(next.id);pending.push(next);}}}
   if(component.length===1){result.push({shape,x:60,y:60+loose++*150});continue;}
   const layers=new Map();for(const item of component){const r=rank.get(item.id);if(!layers.has(r))layers.set(r,[]);layers.get(r).push(item);}
   const width=Math.max(...[...layers.values()].map(layer=>layer.reduce((sum,item)=>sum+Math.max(220,item.width)+60,0)));
   let y=60;for(const [r,layer] of [...layers].sort((a,b)=>a[0]-b[0])){let x=column+(width-layer.reduce((sum,item)=>sum+Math.max(220,item.width)+60,0))/2;for(const item of layer){const cell=Math.max(220,item.width);result.push({shape:item,x:x+(cell-item.width)/2,y});x+=cell+60;}y+=Math.max(80,...layer.map(item=>item.height))+90;}
   column+=width+80;
  }
  return result;
 };
 return {linkIds,documentIds,description,issues,searchable,verticalLayout};
});
