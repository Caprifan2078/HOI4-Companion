'use strict';
// HOI4 province raster: uncompressed 24-bit BMP, top-left pixel coordinates.
// Local input only; positions are representative pixels, not in-game unit positions.
const bitmapMaxPixels=32*1024*1024, bitmapMaxBytes=100*1024*1024;
function scanProvinceBitmap(bytes, provinces){
  if(!(bytes instanceof Uint8Array)||bytes.byteLength<54||bytes.byteLength>bitmapMaxBytes)throw new Error('Invalid BMP size');
  if(!(provinces instanceof Map)||!provinces.size||provinces.size>100000)throw new Error('Invalid province definitions');
  const dv=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  if(dv.getUint16(0,true)!==0x4d42)throw new Error('Not a BMP');
  const size=dv.getUint32(2,true),offset=dv.getUint32(10,true),dib=dv.getUint32(14,true);
  if(dib<40||dib>124||offset<14+dib||offset>bytes.length)throw new Error('Unsupported BMP header');
  const width=dv.getInt32(18,true),signedHeight=dv.getInt32(22,true),height=Math.abs(signedHeight);
  if(width<1||height<1||width*height>bitmapMaxPixels||width>32768||height>32768)throw new Error('BMP dimensions exceed limit');
  if(dv.getUint16(26,true)!==1||dv.getUint16(28,true)!==24||dv.getUint32(30,true)!==0)throw new Error('Only uncompressed 24-bit BMP is supported');
  const stride=Math.ceil(width*3/4)*4,end=offset+stride*height;
  if(end>bytes.length||(size!==0&&(size<end||size>bytes.length)))throw new Error('Truncated or inconsistent BMP');
  const colors=new Map();for(const [id,p] of provinces){if(!Number.isSafeInteger(id)||id<1||!p||!Array.isArray(p.rgb)||p.rgb.length!==3||p.rgb.some(c=>!Number.isInteger(c)||c<0||c>255))throw new Error('Invalid province color');const key=p.rgb[0]*65536+p.rgb[1]*256+p.rgb[2];if(key===0||colors.has(key))throw new Error('Duplicate or reserved province color');colors.set(key,{id,count:0,sx:0,sy:0});}
  const row=y=>offset+(signedHeight<0?y:height-1-y)*stride;
  const keyAt=i=>bytes[i+2]*65536+bytes[i+1]*256+bytes[i];
  let unknownPixels=0,reservedPixels=0;const unknownColors=new Set();
  for(let y=0;y<height;y++){let i=row(y);for(let x=0;x<width;x++,i+=3){const key=keyAt(i),p=colors.get(key);if(p){p.count++;p.sx+=x;p.sy+=y}else if(key===0)reservedPixels++;else{unknownPixels++;if(unknownColors.size<20)unknownColors.add(key)}}}
  for(const p of colors.values())if(p.count){p.cx=p.sx/p.count;p.cy=p.sy/p.count;p.best=Infinity;}
  // Choose an actual pixel of each province nearest its raster centroid.
  for(let y=0;y<height;y++){let i=row(y);for(let x=0;x<width;x++,i+=3){const p=colors.get(keyAt(i));if(!p)continue;const d=(x-p.cx)**2+(y-p.cy)**2;if(d<p.best){p.best=d;p.x=x;p.y=y}}}
  const positions=new Map(),missing=[];for(const p of colors.values()){if(p.count)positions.set(p.id,{x:p.x,y:p.y,pixels:p.count});else missing.push(p.id)}
  const factor=Math.min(1,1400/width,800/height),previewWidth=Math.max(1,Math.floor(width*factor)),previewHeight=Math.max(1,Math.floor(height*factor));
  const summary={matched:positions.size,missing:missing.length,missingSample:missing.slice(0,20),unknownPixels,reservedPixels,unknownColorSample:[...unknownColors].map(k=>k.toString(16).padStart(6,'0'))};
  return {bytes,width,height,signedHeight,offset,stride,positions,previewWidth,previewHeight,summary,colors:new Map([...colors].map(([key,p])=>[key,p.id]))};
}
// Reattach interactive methods after transferring validated raster data from a worker.
function hydrateProvinceBitmap(data){
  const {bytes,width,height,signedHeight,offset,stride,positions,previewWidth,previewHeight,summary,colors}=data;
  const row=y=>offset+(signedHeight<0?y:height-1-y)*stride;
  const keyAt=i=>bytes[i+2]*65536+bytes[i+1]*256+bytes[i];
  function viewport(zoom=1,cx=width/2,cy=height/2){
    if(!Number.isFinite(zoom)||zoom<1||zoom>16||!Number.isFinite(cx)||!Number.isFinite(cy))throw new RangeError('Invalid viewport');
    const w=width/zoom,h=height/zoom;
    return {zoom,x:Math.max(0,Math.min(width-w,cx-w/2)),y:Math.max(0,Math.min(height-h,cy-h/2)),w,h};
  }
  function validateView(v){
    if(!v||!Number.isFinite(v.zoom)||v.zoom<1||v.zoom>16||!Number.isFinite(v.x)||!Number.isFinite(v.y)||v.x<0||v.y<0||v.w!==width/v.zoom||v.h!==height/v.zoom||v.x>width-v.w||v.y>height-v.h)throw new RangeError('Invalid viewport bounds');
  }
  function sourcePixel(v,x,y){return [Math.min(width-1,Math.floor(v.x+(x+.5)*v.w/previewWidth)),Math.min(height-1,Math.floor(v.y+(y+.5)*v.h/previewHeight))];}
  function pick(v,x,y){
    validateView(v);
    if(!Number.isInteger(x)||!Number.isInteger(y)||x<0||y<0||x>=previewWidth||y>=previewHeight)return null;
    const [sx,sy]=sourcePixel(v,x,y),key=keyAt(row(sy)+sx*3),p=colors.get(key);
    return {id:p??null,x:sx,y:sy,kind:p!==undefined?'province':key===0?'reserved':'unknown'};
  }
  function renderViewport(v){
    validateView(v);const rgba=new Uint8ClampedArray(previewWidth*previewHeight*4);
    for(let y=0;y<previewHeight;y++){const r=row(Math.min(height-1,Math.floor(v.y+(y+.5)*v.h/previewHeight)));for(let x=0;x<previewWidth;x++){const i=r+Math.min(width-1,Math.floor(v.x+(x+.5)*v.w/previewWidth))*3,j=(y*previewWidth+x)*4;rgba[j]=bytes[i+2];rgba[j+1]=bytes[i+1];rgba[j+2]=bytes[i];rgba[j+3]=255;}}
    return rgba;
  }
  function pan(v,dx,dy){validateView(v);return viewport(v.zoom,v.x+v.w/2+dx,v.y+v.h/2+dy);}
  function zoomAt(v,zoom,fx=.5,fy=.5){
    validateView(v);if(!Number.isFinite(fx)||!Number.isFinite(fy)||fx<0||fx>1||fy<0||fy>1)throw new RangeError('Invalid zoom anchor');
    const w=width/zoom,h=height/zoom;return viewport(zoom,v.x+fx*v.w+(.5-fx)*w,v.y+fy*v.h+(.5-fy)*h);
  }
  const rgba=data.rgba??renderViewport(viewport());
  return {width,height,positions,previewWidth,previewHeight,rgba,viewport,pick,renderViewport,pan,zoomAt,summary};
}
function readProvinceBitmap(bytes,provinces){return hydrateProvinceBitmap(scanProvinceBitmap(bytes,provinces));}
function readProvinceBitmapData(bytes,provinces){const data=scanProvinceBitmap(bytes,provinces);data.rgba=hydrateProvinceBitmap(data).rgba;return data;}
function projectRailPath(bitmap,path){
  if(!Array.isArray(path)||path.length>100000)throw new Error('Invalid route path');
  const points=path.map(id=>{const p=bitmap.positions.get(id);return p?{id,x:(p.x+.5)*bitmap.previewWidth/bitmap.width,y:(p.y+.5)*bitmap.previewHeight/bitmap.height}:null});
  const segments=[];for(let i=1;i<points.length;i++){const a=points[i-1],b=points[i];if(!a||!b)continue; // do not bridge missing provinces
    if(Math.abs(b.x-a.x)>bitmap.previewWidth/2){ // avoid across-world straight lines; seam path is uncertain
      continue;
    }segments.push([a,b]);}
  return {points,segments,missing:points.filter(p=>!p).length,omitted:Math.max(0,points.length-1)-segments.length};
}
module.exports={readProvinceBitmap,readProvinceBitmapData,hydrateProvinceBitmap,projectRailPath};
