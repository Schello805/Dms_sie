/* Camera geometry in diagram coordinates, independent of browser SVG getBBox quirks. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.BpmnViewport=api;})(globalThis,()=>{
 'use strict';
 const bounds=elements=>{
  const points=[];
  for(const item of elements){
   if(item.hidden||item.labelTarget?.hidden)continue;
   if(item.waypoints)points.push(...item.waypoints);
   else if([item.x,item.y,item.width,item.height].every(Number.isFinite))points.push({x:item.x,y:item.y},{x:item.x+item.width,y:item.y+item.height});
  }
  const valid=points.filter(point=>Number.isFinite(point.x)&&Number.isFinite(point.y));if(!valid.length)return null;
  const x=Math.min(...valid.map(point=>point.x)),y=Math.min(...valid.map(point=>point.y));
  return{x,y,width:Math.max(1,Math.max(...valid.map(point=>point.x))-x),height:Math.max(1,Math.max(...valid.map(point=>point.y))-y)};
 };
 const fit=(box,width,height,left=24)=>{
  if(!box||width<=left+24||height<=48)return null;
  const scale=Math.max(.01,Math.min(1.15,(width-left-24)/box.width,(height-48)/box.height));
  return{x:box.x+box.width/2-(left+(width-left-24)/2)/scale,y:box.y+box.height/2-height/2/scale,width:width/scale,height:height/scale,scale};
 };
 const usable=(state,box,width,height,optimal)=>{
  if(!state||!box||!optimal||![state.x,state.y,state.zoom].every(Number.isFinite)||state.zoom<.01||state.zoom>3||state.zoom<optimal.scale*.55)return false;
  const w=width/state.zoom,h=height/state.zoom;
  const overlapX=Math.min(state.x+w/2,box.x+box.width)-Math.max(state.x-w/2,box.x);
  const overlapY=Math.min(state.y+h/2,box.y+box.height)-Math.max(state.y-h/2,box.y);
  return overlapX*state.zoom>=24&&overlapY*state.zoom>=24;
 };
 return{bounds,fit,usable};
});
