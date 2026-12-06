const test=require('node:test');
const assert=require('node:assert/strict');
const {referenceSuite}=require('../src/reference-suite.cjs');
const {referenceStore}=require('../src/reference-store.cjs');
const suite=referenceSuite(),key='hoi4.doctrineSuite.v1';
function memory(){let map=new Map();return {getItem:k=>map.get(k)??null,setItem:(k,v)=>map.set(k,v),removeItem:k=>map.delete(k)}}
const sample=(i=0)=>({schema:'hoi4-doctrine-reference-v1',gameConditions:'fixture '+i,source:'synthetic',composition:{test_unit:9},grand:'test_doctrine',path:{},lar:true,rows:[{key:'org',observed:20,model:20}]});
test('persist, reopen and deduplicate',()=>{let d=memory(),a=referenceStore(suite,d);assert.equal(a.mode,'ready');a.write([sample(),sample()]);assert.deepEqual(referenceStore(suite,d).initial,[suite.clean(sample())]);});
test('import report only uses validated cases',()=>{assert.deepEqual(suite.decode({schema:'hoi4-doctrine-suite-report-v1',cases:[sample()],results:[{bogus:true}]}),[suite.clean(sample())]);assert.throws(()=>suite.decode({schema:'hoi4-doctrine-suite-report-v1',cases:[null]}));});
test('quota and unavailable storage',()=>{let d=memory(),a=referenceStore(suite,d);a.write([sample()]);let old=d.getItem(key);let b=referenceStore(suite,{...d,setItem(){throw Error('quota')}});assert.throws(()=>b.write([sample(1)]));assert.equal(d.getItem(key),old);assert.equal(referenceStore(suite,{getItem(){throw Error('blocked')}}).write([sample()]).saved,false);});
test('preserve damaged records until explicit removal',()=>{let d=memory();d.setItem(key,'broken');let a=referenceStore(suite,d);assert.equal(a.mode,'damaged');assert.throws(()=>a.write([]));assert.equal(a.raw,'broken');assert.deepEqual(a.discardDamaged(),[]);assert.equal(d.getItem(key),null);d.setItem(key,'bad');a.reload();d.setItem(key,'other');assert.throws(()=>a.discardDamaged());assert.equal(d.getItem(key),'other');});
test('readback failure and invalid envelope',()=>{let d=memory(),a=referenceStore(suite,{...d,setItem(k,v){d.setItem(k,v);d.removeItem(k)}});assert.throws(()=>a.write([sample()]));assert.equal(a.mode,'conflict');assert.throws(()=>a.decode(JSON.stringify(sample())));});
test('500 fixture round trip',()=>{let a=referenceStore(suite,memory()),cases=Array.from({length:500},(_,i)=>sample(i));a.write(cases);assert.deepEqual(a.reload(),cases.map(suite.clean));assert.throws(()=>a.write([...cases,sample(501)]));});
test('1000 deterministic updates and 1000 stale-writer rejections',()=>{let d=memory(),a=referenceStore(suite,d),seed=212;for(let i=0;i<1000;i++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;let current=Array.from({length:1+seed%12},(_,j)=>sample(i*12+j));let stale=referenceStore(suite,d);a.write(current);assert.deepEqual(referenceStore(suite,d).initial,current.map(suite.clean));assert.throws(()=>stale.write([sample(-1)]));assert.equal(d.getItem(key),a.raw);}});

test('current snapshots stay up to date and cannot mutate internal state',()=>{let d=memory(),a=referenceStore(suite,d);a.write([sample(1)]);assert.deepEqual(a.initial,[suite.clean(sample(1))]);let x=a.reload();x[0].rows[0].observed=999;assert.equal(a.initial[0].rows[0].observed,20);let y=a.initial;y[0].composition.test_unit=25;assert.equal(a.initial[0].composition.test_unit,9);a.write([sample(2)]);assert.deepEqual(a.initial,[suite.clean(sample(2))]);});

test('oversize UTF-8 input is rejected before decoding',()=>{
 let a=referenceStore(suite,memory());
 let raw=JSON.stringify({schema:'hoi4-doctrine-suite-v1',cases:[],padding:'я'.repeat(2200000)});
 assert.ok(raw.length<4*1024*1024);assert.throws(()=>a.decode(raw),/размер/);
});
test('unavailable storage preserves an independent pending export',()=>{
 let a=referenceStore(suite,{getItem(){throw Object.create(null)}});
 assert.equal(a.mode,'unavailable');assert.equal(a.write([sample(7)]).saved,false);
 assert.deepEqual(a.pending,[suite.clean(sample(7))]);let p=a.pending;p[0].rows[0].observed=999;
 assert.equal(a.pending[0].rows[0].observed,20);
});
test('failed preflight read keeps confirmed snapshot and pending edits',()=>{
 let d=memory(),blocked=false,a=referenceStore(suite,{...d,getItem(k){if(blocked)throw Error('blocked');return d.getItem(k)}});
 a.write([sample(1)]);let old=a.raw;blocked=true;
 assert.throws(()=>a.write([sample(2)]));assert.equal(a.mode,'unavailable');assert.equal(a.raw,old);
 assert.deepEqual(a.initial,[suite.clean(sample(1))]);assert.deepEqual(a.pending,[suite.clean(sample(2))]);
 blocked=false;a.reload();assert.deepEqual(a.pending,[suite.clean(sample(2))]);a.write(a.pending);assert.equal(a.pending,null);
});
test('write throwing after persistence is recognized by readback',()=>{
 let d=memory(),a=referenceStore(suite,{...d,setItem(k,v){d.setItem(k,v);throw Error('late')}});
 assert.equal(a.write([sample(3)]).saved,true);assert.equal(a.mode,'ready');assert.equal(a.pending,null);
 assert.deepEqual(a.initial,[suite.clean(sample(3))]);
});
test('failed write with competing value never claims previous bytes intact',()=>{
 let d=memory(),a=referenceStore(suite,{...d,setItem(k,v){d.setItem(k,'other');throw Error('late')}});
 assert.throws(()=>a.write([sample(4)]),/не подтверждена/);assert.equal(a.mode,'conflict');
 assert.equal(d.getItem(key),'other');assert.deepEqual(a.pending,[suite.clean(sample(4))]);
});
test('uncertain removal requires a reload before retry',()=>{
 let d=memory();d.setItem(key,'broken');let block=false;
 let a=referenceStore(suite,{...d,removeItem(){block=true;throw Error('blocked')},getItem(k){if(block)throw Error('blocked');return d.getItem(k)}});
 assert.throws(()=>a.discardDamaged());assert.equal(a.mode,'conflict');assert.equal(a.raw,'broken');
 assert.throws(()=>a.discardDamaged(),/Нет повреждённой/);assert.equal(d.getItem(key),'broken');
});
test('successful deletion reported even when storage throws after removal',()=>{
 let d=memory();d.setItem(key,'broken');let a=referenceStore(suite,{...d,removeItem(k){d.removeItem(k);throw Error('late')}});
 assert.deepEqual(a.discardDamaged(),[]);assert.equal(a.mode,'ready');assert.equal(a.raw,null);
});
