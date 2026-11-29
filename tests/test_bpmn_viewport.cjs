const assert=require('node:assert/strict');
const {bounds,fit,usable}=require('../dms/static/dms/bpmn-viewport.js');
const box=bounds([{x:-120,y:60,width:220,height:90},{x:900,y:750,width:220,height:90},{waypoints:[{x:10,y:25},{x:200,y:105}]},{x:-9999,y:-9999,width:30,height:30,hidden:true}]);
assert.deepEqual(box,{x:-120,y:25,width:1240,height:815});
for(const [width,height,left] of [[1216,500,24],[780,900,24],[360,500,24],[1000,650,200]]){
 const view=fit(box,width,height,left);
 const screen={left:(box.x-view.x)*view.scale,right:(box.x+box.width-view.x)*view.scale,top:(box.y-view.y)*view.scale,bottom:(box.y+box.height-view.y)*view.scale};
 assert(screen.left>=left-1e-6&&screen.right<=width-24+1e-6);
 assert(screen.top>=24-1e-6&&screen.bottom<=height-24+1e-6);
 assert(Math.abs((screen.left+screen.right)/2-(left+(width-left-24)/2))<1e-6);
 assert(usable({x:view.x+view.width/2,y:view.y+view.height/2,zoom:view.scale},box,width,height,view));
 assert(!usable({x:1e8,y:1e8,zoom:1},box,width,height,view));
 assert(!usable({x:500,y:400,zoom:view.scale/4},box,width,height,view));
}
assert.equal(fit(box,0,0),null);
assert.equal(bounds([]),null);
console.log('Centred fits, stencil clearance, small viewports and stale view rejection passed.');
