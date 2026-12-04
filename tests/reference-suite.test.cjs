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
