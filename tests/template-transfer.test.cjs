const test=require('node:test'),assert=require('node:assert/strict');
const {validateDivisionTransfer:v,decodeDivisionTransfer:d,transferSchema,transferMaxBytes}=require('../src/template-transfer.cjs');
const fixture=()=>({schema:transferSchema,name:'Пехота',gameVersion:'1.test',modFingerprint:'vanilla-declared',source:'designer',widthUnit:'combat-width',supplyUnit:'supply-per-division',width:21,supply:0.875});
test('exact roundtrip, BOM, extra properties not propagated',()=>{let x=fixture();assert.deepEqual(d('\ufeff'+JSON.stringify({...x,unexpected:'private'})),x);assert.notEqual(v(x),x)});
test('metadata required; control characters rejected',()=>{for(const k of ['name','gameVersion','modFingerprint','source'])for(const x of [undefined,null,5,' ','bad\nline','a'.repeat(257)])assert.throws(()=>v({...fixture(),[k]:x}));});
test('unknown version and units rejected',()=>{for(const k of ['schema','widthUnit','supplyUnit'])assert.throws(()=>v({...fixture(),[k]:'unknown'}));});
test('invalid metrics rejected without coercion',()=>{for(const k of ['width','supply'])for(const x of [null,'1',NaN,Infinity,-1,1001,0.0001])assert.throws(()=>v({...fixture(),[k]:x}));assert.throws(()=>v({...fixture(),width:0}));assert.equal(v({...fixture(),supply:0}).supply,0)});
test('malformed JSON and UTF8 byte limit',()=>{assert.throws(()=>d('{'));assert.throws(()=>d(' '.repeat(transferMaxBytes+1)));assert.throws(()=>d(JSON.stringify({...fixture(),extra:'я'.repeat(9000)})),/16 KiB/);});
test('500 exact numeric cases',()=>{for(let i=1;i<=500;i++){let x={...fixture(),width:i/100,supply:i/1000};assert.deepEqual(d(JSON.stringify(x)),x)}});
