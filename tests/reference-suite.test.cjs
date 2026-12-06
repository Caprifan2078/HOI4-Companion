const test = require('node:test');
const assert = require('node:assert/strict');
const { referenceSuite } = require('../src/reference-suite.cjs');
const suite = referenceSuite();
const sample = (n = 1, observed = 20) => ({
  schema: 'hoi4-doctrine-reference-v1', gameConditions: 'synthetic fixture '+n,
  source: 'synthetic', composition: { test_unit: n }, grand: 'test_doctrine',
  path: {}, lar: true, rows: [{ key: 'org', observed, model: 20 }]
});
test('deduplication and portable format', () => {
  assert.equal(suite.merge([sample()], [sample()]).length, 1);
  assert.deepEqual(suite.decode({schema:'hoi4-doctrine-suite-v1',cases:[sample()]}), [suite.clean(sample())]);
});
test('invalid inputs never become evidence', () => {
  for (const bad of [null, {}, {...sample(),grand:undefined},
    {...sample(),composition:JSON.parse('{"__proto__":1}')},
    {...sample(),composition:{test_unit:26}},
    {...sample(),path:{wrong:{id:'test',level:0}}},
    {...sample(),rows:[{key:'org',observed:NaN,model:0}]},
    {...sample(),rows:[...sample().rows,...sample().rows]}]) {
    assert.throws(() => suite.clean(bad));
  }
});
test('pass, fail, unavailable and zero observations remain distinct', () => {
  const report = suite.run([sample(1),sample(2,10),sample(3,0)], c =>
    c.test_unit===3 ? {} : {org:20});
  assert.deepEqual(report.totals,{pass:1,fail:1,unavailable:1,changed:0,unknownConditions:0});
  assert.equal(report.metrics.rec.maxAbs,null);
  assert.equal(report.metrics.org.maxAbs,10);
  assert.equal(suite.run([sample()],()=>({org:20.01})).totals.pass,1);
  assert.equal(suite.run([sample()],()=>{throw Error('missing')}).totals.unavailable,1);
});
test('500-case collection and deterministic tolerance checks', () => {
  let seed=123456;
  const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
  for(let i=0;i<1000;i++){
    const current=rand()*10000, observed=rand()*10000, abs=rand()*10, rel=rand()*10;
    const r=suite.run([sample(1,observed)],()=>({org:current}),{absolute:abs,relative:rel}).results[0].rows[0];
    assert.equal(r.delta,current-observed);
    assert.equal(r.status,Math.abs(current-observed)<=Math.max(abs,observed*rel/100)?'pass':'fail');
  }
  const cases=Array.from({length:500},(_,i)=>({...sample(),gameConditions:'synthetic '+i}));
  assert.equal(suite.run(cases,()=>({org:20})).totals.pass,500);
  assert.equal(suite.merge(cases,cases).length,500);
  assert.throws(()=>suite.merge(cases,[{...sample(),gameConditions:'extra'}]));
});

test('zero tolerance is exact, even near maximum supported value', () => {
  const c=sample(1,1e12-0.0001220703125);
  c.rows[0].model=c.rows[0].observed;
  const report=suite.run([c],()=>({org:1e12}),{absolute:0,relative:0});
  assert.equal(report.totals.fail,1);
  assert.equal(report.totals.changed,1);
  assert.equal(suite.run([c],()=>({org:c.rows[0].observed}),{absolute:0,relative:0}).totals.pass,1);
});
test('small positive tolerance never absorbs a much larger representable error',()=>{
  const c=sample(1,1e12-0.0009765625);
  c.rows[0].model=c.rows[0].observed;
  assert.equal(suite.run([c],()=>({org:1e12}),{absolute:0.0001,relative:0}).totals.fail,1);
});
test('accessor result cannot interrupt other metrics or subsequent cases',()=>{
  const c=sample();c.rows.push({key:'hp',observed:10,model:10});
  let accessed=0;
  const report=suite.run([c,sample(2)],composition=>composition.test_unit===1?{
    get org(){accessed++;throw Error('getter failed')},hp:10
  }:{org:20});
  assert.equal(accessed,0);
  assert.deepEqual(report.totals,{pass:2,fail:0,unavailable:1,changed:0,unknownConditions:0});
  assert.match(report.results[0].error,/org/);
});
test('descriptor failure and unprintable exceptions are isolated',()=>{
  const c=sample();
  const r=suite.run([c,sample(2),sample(3)],comp=>{
    if(comp.test_unit===1)return new Proxy({},{getOwnPropertyDescriptor(){throw Error('trap')}});
    if(comp.test_unit===2)throw Object.create(null);
    return {org:20};
  });
  assert.equal(r.totals.pass,1);assert.equal(r.totals.unavailable,2);
  assert.match(r.results[0].error,/org/);assert.ok(r.results[1].error);
});
test('tolerance stays constant throughout calculation and report',()=>{
  const tolerance={absolute:0,relative:0};
  const r=suite.run([sample(),sample(2)],()=>{tolerance.absolute=100;return {org:21}},tolerance);
  assert.equal(r.totals.fail,2);assert.deepEqual(r.tolerance,{absolute:0,relative:0});
});

test('10,000 adjacent representable numbers across magnitudes cannot pass exact comparison',()=>{
  const buffer=new ArrayBuffer(8), view=new DataView(buffer);
  let seed=90321;
  for(let i=0;i<10000;i++){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    const observed=1+seed/2**32*Math.pow(10,i%12);
    view.setFloat64(0,observed);view.setBigUint64(0,view.getBigUint64(0)+1n);
    const current=view.getFloat64(0), c=sample(1,observed);
    c.rows[0].model=observed;
    const r=suite.run([c],()=>({org:current}),{absolute:0,relative:0});
    assert.equal(r.totals.fail,1);assert.equal(r.totals.changed,1);
  }
});
test('500 cases and 3000 metrics with mixed failures, zeroes and unavailable data',()=>{
  const keys=['org','rec','hp','sup','width','mp'];
  const cases=Array.from({length:500},(_,i)=>({...sample(),gameConditions:'fixture '+i,rows:keys.map(key=>({key,observed:0,model:0}))}));
  let index=0;
  const r=suite.run(cases,()=>{const i=index++;if(i%5===0)throw Error('missing');return {org:0,rec:1,hp:0,sup:NaN,width:0,mp:1}}, {absolute:0,relative:0});
  assert.deepEqual(r.totals,{pass:1200,fail:800,unavailable:1000,changed:800,unknownConditions:0});
  for(const key of keys)assert.equal(r.metrics[key].pass+r.metrics[key].fail+r.metrics[key].unavailable,500);
});
