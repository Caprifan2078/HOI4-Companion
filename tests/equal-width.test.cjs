const test=require('node:test'),assert=require('node:assert/strict');
const {fitSupply,minimumSupplyForWidth}=require('../src/logistics.cjs');
test('equal widths match independent exhaustive oracle for 5000 cases',()=>{
  let seed=531;const rnd=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>8)%n};
  for(let k=0;k<5000;k++){
    const f=1+rnd(120),w=1+rnd(20),na=rnd(15),nb=rnd(15),sa=rnd(12),sb=rnd(12),cap=rnd(120);
    for(const budget of [cap,na*sa+nb*sb]){
      let best={a:0,b:0,used:0,supply:0};
      for(let a=0;a<=na;a++)for(let b=0;b<=nb;b++){
        const used=(a+b)*w,supply=a*sa+b*sb;
        if(used<=f&&supply<=budget&&(used>best.used||(used===best.used&&(supply<best.supply||(supply===best.supply&&a>best.a)))))best={a,b,used,supply};
      }
      const got=budget===cap?fitSupply(f/100,w/100,na,w/100,nb,budget/1000,sa/1000,sb/1000):minimumSupplyForWidth(f/100,w/100,na,w/100,nb,sa/1000,sb/1000);
      assert.deepEqual({a:got.a,b:got.b,used:got.used,supply:got.supply},{...best,used:best.used/100,supply:best.supply/1000});
    }
  }
});
test('equal-width zero costs, tie preference and maximum counts',()=>{
  const solve=(sa,sb,budget)=>fitSupply(100,.01,10000,.01,10000,budget,sa,sb);
  assert.equal(solve(0,1,0).a,10000);assert.equal(solve(1,0,0).b,10000);
  assert.equal(solve(1,1,10000).a,10000);assert.equal(solve(2,1,10000).b,10000);
  const out=fitSupply(1,1,0,1,1,1,0,1);assert.equal(out.b,1);
});
