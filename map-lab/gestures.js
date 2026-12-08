// Pointer gestures with one animation frame per draw; no global page zoom interception.
function bindMapGestures(canvas,{enabled=()=>true,transform,pick,reset,zoomStep=1.5}){
 const points=new Map();let moved=false,start=null;
 const clamp=x=>Math.max(0,Math.min(1,x));
 const norm=(x,y)=>{const r=canvas.getBoundingClientRect();return [clamp((x-r.left)/r.width),clamp((y-r.top)/r.height)]};
 const state=()=>{const p=[...points.values()];if(p.length===1)return {x:p[0].x,y:p[0].y,d:0};if(p.length===2)return {x:(p[0].x+p[1].x)/2,y:(p[0].y+p[1].y)/2,d:Math.hypot(p[0].x-p[1].x,p[0].y-p[1].y)};return null};
 const apply=(a,b)=>{if(!a||!b)return;transform(norm(a.x,a.y),norm(b.x,b.y),a.d>1&&b.d>1?b.d/a.d:1)};
 canvas.addEventListener('pointerdown',e=>{if(!enabled()||e.button!==0||points.size>=2)return;points.set(e.pointerId,{x:e.clientX,y:e.clientY});if(points.size===1){start={x:e.clientX,y:e.clientY};moved=false}else moved=true;try{canvas.setPointerCapture(e.pointerId)}catch{};canvas.classList.add('map-dragging')});
 function sample(e){if(!enabled()||!points.has(e.pointerId))return;const prev=points.get(e.pointerId);if(prev.x===e.clientX&&prev.y===e.clientY)return;const a=state();points.set(e.pointerId,{x:e.clientX,y:e.clientY});const b=state();if(!moved&&Math.hypot(b.x-start.x,b.y-start.y)>5){moved=true;apply({x:start.x,y:start.y,d:0},b)}else if(moved)apply(a,b)}
 canvas.addEventListener('pointermove',sample);
 function finish(e,cancel){if(!points.has(e.pointerId))return;if(!cancel)sample(e);const tap=!cancel&&!moved&&points.size===1&&enabled();points.delete(e.pointerId);if(!points.size){canvas.classList.remove('map-dragging');start=null;moved=false}else moved=true;if(tap)pick?.(...norm(e.clientX,e.clientY));}
 canvas.addEventListener('pointerup',e=>finish(e,false));canvas.addEventListener('pointercancel',e=>finish(e,true));canvas.addEventListener('lostpointercapture',e=>finish(e,true));
 canvas.addEventListener('wheel',e=>{if(!enabled())return;e.preventDefault();const p=norm(e.clientX,e.clientY);const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?120:1);transform(p,p,Math.exp(Math.max(-300,Math.min(300,-delta))*.003));},{passive:false});
 canvas.addEventListener('dblclick',e=>{if(enabled()){const p=norm(e.clientX,e.clientY);transform(p,p,zoomStep)}});
 canvas.addEventListener('keydown',e=>{if(!enabled())return;const p=[.5,.5],directions={ArrowLeft:[.7,.5],ArrowRight:[.3,.5],ArrowUp:[.5,.7],ArrowDown:[.5,.3]};if(directions[e.key])transform(p,directions[e.key],1);else if(['+','=','Add'].includes(e.key))transform(p,p,zoomStep);else if(['-','Subtract'].includes(e.key))transform(p,p,1/zoomStep);else if(e.key==='Home')reset?.();else if(e.key==='Enter'||e.key===' ')pick?.(...p);else return;e.preventDefault()});
 return ()=>{points.clear();start=null;moved=false;canvas.classList.remove('map-dragging')};
}
