/* Exact source-pixel lookup and aspect-correct regional camera. No game assets. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.GameMapCore=api})(globalThis,()=>{
'use strict';
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function camera(W,H,w,h,z=1,cx=W/2,cy=H/2){if(![W,H,w,h,z,cx,cy].every(Number.isFinite)||Math.min(W,H,w,h)<=0)throw Error('Invalid map camera');z=clamp(z,1,128);const scale=Math.min(w/W,h/H)*z;const vw=w/scale,vh=h/scale;const axis=(c,n,v)=>v>=n?n/2:clamp(c,v/2,n-v/2);return {W,H,w,h,z,scale,cx:axis(cx,W,vw),cy:axis(cy,H,vh)};}
function world(c,x,y){return [c.cx+(x-.5)*c.w/c.scale,c.cy+(y-.5)*c.h/c.scale]}
function screen(c,x,y){return [(.5+(x-c.cx)*c.scale/c.w),(.5+(y-c.cy)*c.scale/c.h)]}
function move(c,a,b,f){if(![...a,...b,f].every(Number.isFinite)||f<=0)return c;const [x,y]=world(c,...a),n=camera(c.W,c.H,c.w,c.h,c.z*f);return camera(c.W,c.H,c.w,c.h,n.z,x-(b[0]-.5)*c.w/n.scale,y-(b[1]-.5)*c.h/n.scale)}
function fit(c,b){const [x0,y0,x1,y1]=b;const s=Math.min(c.w*.8/Math.max(1,x1-x0+1),c.h*.8/Math.max(1,y1-y0+1));return camera(c.W,c.H,c.w,c.h,s/Math.min(c.w/c.W,c.h/c.H),(x0+x1+1)/2,(y0+y1+1)/2)}
function pixelKey(r,x,y){if(!Number.isFinite(x)||!Number.isFinite(y)||x<0||y<0||x>=r.width||y>=r.height)return -1;x=Math.floor(x);y=Math.floor(y);const i=r.offset+(r.signedHeight<0?y:r.height-1-y)*r.stride+x*3;return r.bytes[i+2]*65536+r.bytes[i+1]*256+r.bytes[i]}
function pick(r,c,nx,ny){const [x,y]=world(c,nx,ny),key=pixelKey(r,x,y);return key<0?null:{id:r.colors.get(key)??null,x:Math.floor(x),y:Math.floor(y),kind:r.colors.has(key)?'province':key===0?'reserved':'unknown'}}
function raster(r,c,w,h,palette,selected=null){
 const out=new Uint8ClampedArray(w*h*4),background=0x192e36,xoffset=new Int32Array(w),bytes=r.bytes;
 for(let x=0;x<w;x++){const sx=Math.floor(c.cx+((x+.5)/w-.5)*c.w/c.scale);xoffset[x]=sx<0||sx>=r.width?-1:sx*3;}
 // Hoist scanline addressing and reuse the last palette lookup on contiguous pixels.
 let lastKey=-2,lastColor=0;
 for(let y=0;y<h;y++){const sy=Math.floor(c.cy+((y+.5)/h-.5)*c.h/c.scale),row=sy<0||sy>=r.height?-1:r.offset+(r.signedHeight<0?sy:r.height-1-sy)*r.stride;
  for(let x=0;x<w;x++){const off=xoffset[x];let key=-1;if(row>=0&&off>=0){const j=row+off;key=bytes[j+2]*65536+bytes[j+1]*256+bytes[j]}
   if(key!==lastKey){lastKey=key;let color=key<0?background:palette.get(key)??key;if(selected!==null&&key===selected){color=(((color>>16&255)+255)>>1)*65536+(((color>>8&255)+240)>>1)*256+(((color&255)+170)>>1)}lastColor=color;}
   const i=(y*w+x)*4;out[i]=lastColor>>16;out[i+1]=lastColor>>8&255;out[i+2]=lastColor&255;out[i+3]=255;
  }
 }return out;
}
const pack=rgb=>rgb[0]*65536+rgb[1]*256+rgb[2];
const terrain={plains:0x91a46b,forest:0x4d7554,hills:0x93895d,mountain:0x8e8f91,desert:0xc2a674,jungle:0x36654f,marsh:0x627c70,urban:0xa79c96};
function ownerColor(s){let h=0;for(const ch of s)h=(Math.imul(h,31)+ch.codePointAt(0))>>>0;return [0x729887,0xa28772,0x8292ae,0xa48494,0x94a365,0xb7a06c,0x689ba1,0x9a8baf,0xb88970,0x8ba4b4,0x739366,0xa3a07e][h%12]}
function palette(map,states,date,mode){const out=new Map();for(const p of map.provinces.values()){const key=pack(p.rgb);if(mode==='province'){out.set(key,key);continue}if(p.type!=='land'){out.set(key,p.type==='lake'?0x33515e:0x24414f);continue}if(mode==='owner'){const row=states?.states.get(states.provinceToState.get(p.id)),owner=row?.owners[date]?.tag;out.set(key,owner?(states.colors?.has(owner)?pack(states.colors.get(owner)):ownerColor(owner)):0x777e79)}else out.set(key,Object.hasOwn(terrain,p.terrain)?terrain[p.terrain]:0x888d77)}return out}
function projectLines(map,r){const lines=[];let omitted=0;for(const e of map.segments.values()){const a=r.positions.get(e.a),b=r.positions.get(e.b);if(!a||!b||Math.abs(a.x-b.x)>r.width/2){omitted++;continue}lines.push({a,b,level:e.levels[0],conflict:e.levels.length>1})}return {lines,omitted}}
return Object.freeze({camera,world,screen,move,fit,pixelKey,pick,raster,pack,palette,projectLines});
});
