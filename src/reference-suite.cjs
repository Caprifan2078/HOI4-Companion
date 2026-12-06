function referenceSuite(){
 const fields=['org','rec','hp','sup','width','mp'],tracks=['infantry','combat_support','armor','operations'],id=/^[A-Za-z0-9_]{1,160}$/;
 const plain=x=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&[Object.prototype,null].includes(Object.getPrototypeOf(x));
 const num=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0&&x<=1e12;
 const fail=s=>{throw Error(s)};
 function clean(x){
  if(!plain(x)||x.schema!=='hoi4-doctrine-reference-v1'||!plain(x.composition)||!plain(x.path)||typeof x.grand!=='string'||!id.test(x.grand)||typeof x.lar!=='boolean'||typeof x.gameConditions!=='string'||x.gameConditions.length>400)fail('Неверный формат контрольного примера');
  const c=Object.entries(x.composition).sort(([a],[b])=>a<b?-1:a>b?1:0);if(!c.length||c.length>35||c.some(([k,n])=>!id.test(k)||['constructor','prototype','__proto__'].includes(k)||!Number.isInteger(n)||n<1||n>25)||c.reduce((s,[,n])=>s+n,0)>35)fail('Неверный состав');
  const p={};for(const [k,v] of Object.entries(x.path)){if(!tracks.includes(k)||!plain(v)||typeof v.id!=='string'||!id.test(v.id)||!Number.isInteger(v.level)||v.level<0||v.level>100)fail('Неверная специализация');p[k]={id:v.id,level:v.level}}
  if(!Array.isArray(x.rows)||!x.rows.length||x.rows.length>fields.length)fail('Неверные контрольные показатели');
  const seen=new Set(),rows=[];for(const r of x.rows){if(!plain(r)||!fields.includes(r.key)||seen.has(r.key)||!num(r.observed)||!num(r.model))fail('Неверное или повторное контрольное значение');seen.add(r.key);rows.push({key:r.key,observed:r.observed,model:r.model})}rows.sort((a,b)=>fields.indexOf(a.key)-fields.indexOf(b.key));
  // Retain the historical source descriptor, not untrusted calculated details or embedded HTML.
  const source=typeof x.source==='string'?x.source.slice(0,400):plain(x.source)?Object.fromEntries(['version','blob','generated','url'].filter(k=>typeof x.source[k]==='string').map(k=>[k,x.source[k].slice(0,400)])):null;
  return {schema:x.schema,gameConditions:x.gameConditions.trim(),source,composition:Object.fromEntries(c),grand:x.grand,path:Object.fromEntries(tracks.filter(k=>p[k]).map(k=>[k,p[k]])),lar:x.lar,rows};
 }
 function merge(old, incoming){if(!Array.isArray(old)||!Array.isArray(incoming)||old.length+incoming.length>1000)fail('Лимит импорта: 1000 примеров');const result=[],seen=new Set();for(const x of [...old,...incoming]){const v=clean(x),key=JSON.stringify(v);if(seen.has(key))continue;seen.add(key);result.push(v);if(result.length>500)fail('Лимит набора: 500 примеров')}return result;}
 function decode(x){if(plain(x)&&['hoi4-doctrine-suite-v1','hoi4-doctrine-suite-report-v1'].includes(x.schema)&&Array.isArray(x.cases))return merge([],x.cases);return [clean(x)];}
 // Calculator output is a data record, not executable accessors. Errors affect
 // only the relevant case/metric; all other evidence remains available.
 function describeError(e){try{return String(e?.message||e).slice(0,300)||'Ошибка расчёта'}catch{return 'Ошибка расчёта'}}
 function run(cases,calculate,tolerance={absolute:0.01,relative:0}){
  if(!plain(tolerance)||!num(tolerance.absolute)||!num(tolerance.relative)||tolerance.relative>100)fail('Неверный допуск');
  if(typeof calculate!=='function')fail('Нет расчётного ядра');
  const fixedTolerance={absolute:tolerance.absolute,relative:tolerance.relative};
  const totals={pass:0,fail:0,unavailable:0,changed:0,unknownConditions:0};
  const metrics=Object.fromEntries(fields.map(k=>[k,{pass:0,fail:0,unavailable:0,maxAbs:null}]));
  const results=merge([],cases).map((c,index)=>{
   let actual,error='';
   const note=message=>{error=[error,message].filter(Boolean).join('; ').slice(0,300)};
   try{actual=calculate(c.composition,c.path,c.grand,c.lar);if(!plain(actual))fail('Нет результата')}catch(e){actual=null;note(describeError(e))}
   if(!c.gameConditions)totals.unknownConditions++;
   const rows=c.rows.map(r=>{
    let current=null;
    if(actual){try{
     const descriptor=Object.getOwnPropertyDescriptor(actual,r.key);
     if(descriptor){if(Object.hasOwn(descriptor,'value'))current=descriptor.value;else note(r.key+': недопустимый accessor')}
    }catch(e){note(r.key+': '+describeError(e))}}
    let status='unavailable',delta=null,drift=null;
    const limit=Math.max(fixedTolerance.absolute,Math.abs(r.observed)*fixedTolerance.relative/100);
    if(num(current)){
     delta=current-r.observed;drift=current-r.model;
     // Exact comparison at zero tolerance. For a positive tolerance, allow
     // bounded rounding noise, never an allowance larger than 1e-9 of it.
     const epsilon=limit===0?0:Math.min(Number.EPSILON*8*Math.max(1,current,r.observed),limit*1e-9);
     status=Math.abs(delta)<=limit+epsilon?'pass':'fail';
     if(current!==r.model)totals.changed++;
     metrics[r.key].maxAbs=Math.max(metrics[r.key].maxAbs??0,Math.abs(delta));
    }
    totals[status]++;metrics[r.key][status]++;
    return {...r,current:num(current)?current:null,delta,drift,limit,status};
   });
   return {index,gameConditions:c.gameConditions,grand:c.grand,error,rows};
  });
  return {totals,metrics,results,tolerance:fixedTolerance};
 }
 return {clean,merge,decode,run};
}

module.exports = { referenceSuite };
