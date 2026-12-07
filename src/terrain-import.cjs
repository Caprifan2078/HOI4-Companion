'use strict';
// Literal provincial terrain widths only. No scripts, mod precedence or inferred defaults.
const terrainFileLimit=1024*1024;
const terrainKey=/^[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}$/;
function terrainWidths(text){
  if(typeof text!=='string'||text.length>terrainFileLimit||text.includes('\0'))throw Error('Некорректный файл местности');
  let i=0,pending,hasPending=false,tokens=0;
  function next(){
    if(hasPending){hasPending=false;return pending;}
    while(i<text.length){if(/\s/.test(text[i])){i++;continue;}if(text[i]==='#'){while(i<text.length&&!/[\r\n]/.test(text[i]))i++;continue;}break;}
    if(i===text.length)return null;
    if(++tokens>200000)throw Error('Лимит токенов местности');
    const start=i,c=text[i++];
    if('{}=<>!?'.includes(c)){if('<>!?'.includes(c)&&text[i]==='=')i++;return {kind:'op',s:text.slice(start,i)};}
    if(c==='"'){let s='';while(i<text.length){const q=text[i++];if(q==='"')return {kind:'quoted',s};if(q==='\\'&&i<text.length&&['"','\\'].includes(text[i]))s+=text[i++];else s+=q;if(i-start>65536)throw Error('Слишком длинная строка');}throw Error('Незакрытая строка');}
    while(i<text.length&&!/[\s{}=<>!?#"]/.test(text[i]))i++;
    if(i-start>65536)throw Error('Слишком длинный токен');return {kind:'atom',s:text.slice(start,i)};
  }
  function peek(){if(!hasPending){pending=next();hasPending=true;}return pending;}
  const is=(t,s)=>t?.kind==='op'&&t.s===s;
  function block(depth){
    if(depth>64)throw Error('Слишком глубокая вложенность');const fields=[];
    while(true){const k=next();if(!k){if(depth)throw Error('Незакрытый блок');return fields;}if(is(k,'}')){if(!depth)throw Error('Лишняя скобка');return fields;}
      if(is(k,'{')){block(depth+1);continue;}if(k.kind==='op')throw Error('Неожиданный оператор');
      const op=peek();if(!op||op.kind!=='op'||!['=','<','>','<=','>=','!=','?='].includes(op.s))continue;next();const v=next();if(!v||v.kind==='op'&&!is(v,'{'))throw Error('Отсутствует значение');
      fields.push({key:k.s,keyKind:k.kind,op:op.s,value:is(v,'{')?block(depth+1):v});
    }
  }
  const roots=block(0).filter(x=>x.key==='categories');if(!roots.length||roots.some(x=>x.op!=='='||x.keyKind!=='atom'||!Array.isArray(x.value)))throw Error('Нет блока categories');
  const rows=[],skipped=[],seen=new Set();
  function literal(fields,key){const list=fields.filter(x=>x.key===key);if(!list.length)return null;if(list.length!==1||list[0].op!=='='||list[0].keyKind!=='atom'||list[0].value.kind!=='atom')throw Error('Неоднозначное поле '+key);return list[0].value.s;}
  const metric=(s,min)=>{if(!/^(?:\d+(?:\.\d{1,2})?|\.\d{1,2})$/.test(s))throw Error('Ширина должна быть числом с точностью 0,01');const n=Number(s);if(n<min||n>1000)throw Error('Ширина вне диапазона');return n;};
  for(const root of roots)for(const f of root.value){
    if(f.keyKind!=='atom'||!terrainKey.test(f.key)||f.op!=='='||!Array.isArray(f.value)||seen.has(f.key))throw Error('Некорректная или повторная категория '+f.key);
    seen.add(f.key);if(seen.size>256)throw Error('Лимит 256 категорий');
    const naval=literal(f.value,'naval_terrain'),water=literal(f.value,'is_water');
    if([naval,water].some(x=>x!==null&&!['yes','no'].includes(x)))throw Error('Неоднозначный тип местности');
    if(naval==='yes'||water==='yes'){skipped.push({id:f.key,reason:'water'});continue;}
    const base=literal(f.value,'combat_width'),extra=literal(f.value,'combat_support_width');
    if(base===null&&extra===null){skipped.push({id:f.key,reason:'missing'});continue;}
    if(base===null||extra===null)throw Error('Неполная ширина '+f.key);
    rows.push({id:f.key,base:metric(base,.01),extra:metric(extra,0)});
  }
  if(!rows.length)throw Error('Нет буквальных значений ширины сухопутной местности');return {rows,skipped};
}
function validateTerrainSource(value,front){
  if(!value||typeof value!=='object'||Array.isArray(value)||value.kind!=='terrain-file-v1'||typeof value.id!=='string'||!terrainKey.test(value.id)||typeof value.file!=='string'||!value.file.trim()||value.file.length>180||/[\x00-\x1f\x7f/\\]/.test(value.file)||typeof value.sha256!=='string'||!/^sha256:[a-f0-9]{64}$/.test(value.sha256)||front.terrain!=='custom'||value.base!==front.base||value.extra!==front.extra)throw Error('Источник местности не совпадает с параметрами');
  return {kind:'terrain-file-v1',id:value.id,file:value.file,sha256:value.sha256,base:value.base,extra:value.extra};
}
module.exports={terrainFileLimit,terrainWidths,validateTerrainSource};
