/* Offline annual historical reference, never a game-state simulation. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.AtlasCore=api})(globalThis,()=>{
'use strict';
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function bounds(polys){let x0=180,y0=90,x1=-180,y1=-90;for(const p of polys)for(const r of p)for(const [x,lat] of r){const y=-lat;x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y)}return [x0,y0,x1,y1]}
function camera(w,h,x=0,y=0,z=1){if(![w,h,x,y,z].every(Number.isFinite)||w<=0||h<=0)throw Error('Invalid camera');z=clamp(z,1,128);const s=Math.min(w/360,h/180)*z;const lx=Math.max(0,180-w/(2*s)),ly=Math.max(0,90-h/(2*s));return {w,h,x:clamp(x,-lx,lx),y:clamp(y,-ly,ly),z,s}}
function world(c,p){return [c.x+(p[0]-.5)*c.w/c.s,c.y+(p[1]-.5)*c.h/c.s]}
function screen(c,p){return [.5+(p[0]-c.x)*c.s/c.w,.5+(p[1]-c.y)*c.s/c.h]}
function transform(c,a,b,f){if(![...a,...b,f].every(Number.isFinite)||f<=0)return c;const p=world(c,a),n=camera(c.w,c.h,c.x,c.y,c.z*f);return camera(c.w,c.h,p[0]-(b[0]-.5)*c.w/n.s,p[1]-(b[1]-.5)*c.h/n.s,n.z)}
function fit(c,b){const [x0,y0,x1,y1]=b;const s=Math.min(c.w*.84/Math.max(.05,x1-x0),c.h*.84/Math.max(.05,y1-y0));return camera(c.w,c.h,(x0+x1)/2,(y0+y1)/2,s/Math.min(c.w/360,c.h/180))}
// Even-odd ring test includes outer boundary. Coordinates use longitude/latitude.
function ringContains(r,x,y){let inside=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const [ax,ay]=r[j],[bx,by]=r[i];const dx=bx-ax,dy=by-ay;if((dx||dy)&&Math.abs((x-ax)*dy-(y-ay)*dx)<1e-9&&x>=Math.min(ax,bx)-1e-9&&x<=Math.max(ax,bx)+1e-9&&y>=Math.min(ay,by)-1e-9&&y<=Math.max(ay,by)+1e-9)return true;if((ay>y)!==(by>y)&&x<(bx-ax)*(y-ay)/(by-ay)+ax)inside=!inside}return inside}
function contains(polys,x,y){return polys.some(p=>p.reduce((odd,r)=>odd!==ringContains(r,x,-y),false))}
function hits(rows,x,y){return rows.filter(r=>{const [a,b,c,d]=r.bounds;return x>=a&&x<=c&&y>=b&&y<=d&&contains(r.polys,x,y)}).sort((a,b)=>a.areaKm2-b.areaKm2||a.id-b.id)}
const aliases={Q15180:'СССР Советский Союз',Q36:'Польша',Q183:'Германия',Q142:'Франция',Q145:'Великобритания Англия',Q30:'США Америка',Q17:'Япония',Q38:'Италия',Q40:'Австрия',Q213:'Чехословакия',Q148:'Китай',Q159:'Россия',Q29:'Испания',Q33:'Финляндия',Q70802:'Франция',Q23666:'Великобритания Англия',Q178038:'Испания',Q13474305:'Испания',Q203493:'Румыния',Q28:'Венгрия',Q212056:'Монголия',Q17427:'Коммунистический Китай',Q129286:'Британская Индия',Q207991:'Иран',Q43:'Турция',Q16:'Канада',Q408:'Австралия',Q34:'Швеция',Q20:'Норвегия',Q39:'Швейцария',Q31:'Бельгия',Q55:'Нидерланды',Q83286:'Югославия'};
const extra={'Union of Soviet Socialist Republics':'СССР Советский Союз','Nazi Germany':'Германия','Second Polish Republic':'Польша','Czechoslovakia':'Чехословакия','Empire of Japan':'Япония','Kingdom of Italy':'Италия','Republic of Austria':'Австрия','United States of America':'США Америка','United Kingdom':'Великобритания Англия'};
const norm=s=>String(s??'').normalize('NFKD').toLowerCase().replace(/ё/g,'е').replace(/\p{M}/gu,'').trim();
function prepare(d,year){if(d.schema!=='hoi4-historical-reference-v1'||!d.years.includes(year))throw Error('Unsupported atlas data');return d.rows.flatMap((r,id)=>{if(r.from>year||r.to<year)return [];const polys=d.geometries[r.geometry];const alias=(Object.hasOwn(extra,r.name)?extra[r.name]:Object.hasOwn(aliases,r.wikidata)?aliases[r.wikidata]:'');return [{...r,id,polys,bounds:bounds(polys),alias,search:norm([r.name,r.wiki,alias,r.wikidata].join(' '))}]})}
function search(rows,q){const words=norm(q).split(/\s+/).filter(Boolean);return rows.filter(r=>words.every(w=>r.search.includes(w))).sort((a,b)=>a.name.localeCompare(b.name,'en')||a.id-b.id)}
return Object.freeze({bounds,camera,world,screen,transform,fit,ringContains,contains,hits,prepare,search});
});
