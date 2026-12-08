'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
// Exercise the exact bitmap code embedded in the final HTML, not a second implementation.
const html=fs.readFileSync(__dirname+'/../HOI4_Planner027_Map_Studio4_Preview.html','utf8');
const start=html.indexOf('function scanProvinceBitmap(bytes, provinces){'),end=html.indexOf('function projectRailPath(bitmap,path){',start);
assert.ok(start>0&&end>start);
const {readProvinceBitmap}=vm.runInThisContext('(()=>{const bitmapMaxBytes=100*1024*1024,bitmapMaxPixels=32*1024*1024;'+html.slice(start,end)+';return {readProvinceBitmap}})()');
function fixture(w,h,bottomUp=false){
 const stride=Math.ceil(w*3/4)*4,bytes=new Uint8Array(54+stride*h),dv=new DataView(bytes.buffer),defs=new Map([[1,{rgb:[13,47,83]}],[2,{rgb:[76,119,153]}],[3,{rgb:[145,51,29]}]]),ids=[];
 dv.setUint16(0,0x4d42,true);dv.setUint32(2,bytes.length,true);dv.setUint32(10,54,true);dv.setUint32(14,40,true);dv.setInt32(18,w,true);dv.setInt32(22,bottomUp?h:-h,true);dv.setUint16(26,1,true);dv.setUint16(28,24,true);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){const id=(x<Math.floor(w/3)+(y%3)?1:x>=w-2||y%5===0?2:3),[r,g,b]=defs.get(id).rgb,i=54+(bottomUp?h-1-y:y)*stride+x*3;ids.push(id);bytes.set([b,g,r],i)}
 return {w,h,bytes,defs,ids};
}
for(const [w,h] of [[37,11],[11,37],[17,17]])for(const bottomUp of [false,true])test(`exact pixel bounds and cropped picks ${w}x${h} ${bottomUp?'bottom-up':'top-down'}`,()=>{
 const f=fixture(w,h,bottomUp),b=readProvinceBitmap(f.bytes,f.defs);
 for(const id of f.defs.keys()){const xs=[],ys=[];for(let i=0;i<f.ids.length;i++)if(f.ids[i]===id){xs.push(i%w);ys.push(Math.floor(i/w))}assert.deepEqual(b.positions.get(id).bounds,[Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)]);assert.equal(b.positions.get(id).pixels,xs.length)}
 for(const aspect of [null,.5,1,1.5,4])for(const zoom of [1,1.3,4,16])for(const [cx,cy] of [[0,0],[w*.45,h*.6],[w,h]]){
  const view=b.viewport(zoom,cx,cy,aspect),c=b.resizePreview(13,9),render=c.renderViewport(view);assert.ok(view.x>=0&&view.y>=0&&view.x+view.w<=w+1e-8&&view.y+view.h<=h+1e-8);if(aspect!==null)assert.ok(Math.abs(view.w/view.h-aspect)<1e-8);
  for(let y=0;y<9;y++)for(let x=0;x<13;x++){const sx=Math.min(w-1,Math.floor(view.x+(x+.5)*view.w/13)),sy=Math.min(h-1,Math.floor(view.y+(y+.5)*view.h/9)),id=f.ids[sy*w+sx];assert.equal(c.pick(view,x,y).id,id);assert.deepEqual([...render.subarray((y*13+x)*4,(y*13+x)*4+4)],[...f.defs.get(id).rgb,255])}
 }
});
test('pan and zoom retain camera shape and clamp to raster',()=>{const f=fixture(37,11),b=readProvinceBitmap(f.bytes,f.defs),v=b.viewport(2,18,5,1),p=b.pan(v,1e9,-1e9);assert.equal(p.aspect,1);assert.equal(p.x,b.width-p.w);assert.equal(p.y,0);const z=b.zoomAt(v,4,.2,.3);assert.equal(z.aspect,1);assert.ok(Math.abs(v.x+.2*v.w-z.x-.2*z.w)<1e-9);assert.ok(Math.abs(v.y+.3*v.h-z.y-.3*z.h)<1e-9);for(const shape of [0,.49,4.01,Infinity,NaN])assert.throws(()=>b.viewport(1,0,0,shape));assert.throws(()=>b.renderViewport({...v,w:v.w+1}));assert.throws(()=>b.pick({...v,x:-1},0,0))});
