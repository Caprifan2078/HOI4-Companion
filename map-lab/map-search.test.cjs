'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),{find}=require('./map-search.js');
const rows=[{key:'province:10',kind:'province',label:'Провинция 10',aliases:['10']},{key:'state:10',kind:'state',label:'Север',aliases:['10']},{key:'city:10',kind:'city',label:'Орёл',aliases:['10'],score:5},{key:'country:GER',kind:'country',label:'Германия',aliases:['GER']},{key:'city:11',kind:'city',label:'Орёл Южный',score:50}];
test('ambiguous numeric ID preserves all distinct kinds',()=>{assert.deepEqual(find(rows,'10').rows.map(x=>x.key),['city:10','state:10','province:10'])});
test('normalized exact match outranks higher score substring',()=>{assert.deepEqual(find(rows,'  ОРЕЛ ').rows.map(x=>x.key),['city:10','city:11']);assert.equal(find(rows,'ＧＥＲ').rows[0].key,'country:GER')});
test('blank, missing and overlong query produce no results',()=>{for(const q of ['',' ','missing','x'.repeat(161)])assert.deepEqual(find(rows,q),{total:0,rows:[]})});
test('result count independent of display limit; deterministic and non-mutating',()=>{const r=Array.from({length:200},(_,i)=>({key:'city:'+i,kind:'city',label:'Город '+i,score:i})),copy=JSON.stringify(r),result=find(r,'город',60);assert.equal(result.total,200);assert.equal(result.rows.length,60);assert.equal(result.rows[0].score,199);assert.equal(JSON.stringify(r),copy);assert.throws(()=>find(r,'город',101))});
test('numeric query is exact, never confused with a prefix ID',()=>{assert.equal(find(rows,'1').total,0);assert.equal(find(rows,'10').total,3)});
test('full-width and zero-padded numeric queries use the same exact ID',()=>{for(const q of ['１０','00010',' ０１０ '])assert.deepEqual(find(rows,q).rows.map(x=>x.key),['city:10','state:10','province:10']);});
