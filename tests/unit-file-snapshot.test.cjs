'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const {unitInput257}=require('../adapters/unit-file-provenance.cjs');
const sha=bytes=>'sha256:'+createHash('sha256').update(bytes).digest('hex');
test('native hash and decoded text describe the same original bytes after caller mutation',async()=>{
 const bytes=new TextEncoder().encode('original');const expected=sha(bytes);
 const pending=unitInput257('unit.txt',bytes.buffer);bytes.fill(88);
 const result=await pending;assert.equal(result.source.sha256,expected);assert.equal(result.text,'original');assert.equal(result.source.bytes,8);
});
test('caller transfer cannot detach the in-flight source snapshot',async()=>{
 const bytes=new TextEncoder().encode('original');const expected=sha(bytes);
 const pending=unitInput257('unit.txt',bytes.buffer);structuredClone(bytes.buffer,{transfer:[bytes.buffer]});
 const result=await pending;assert.equal(result.source.sha256,expected);assert.equal(result.text,'original');assert.equal(result.source.bytes,8);
});
test('resizable input cannot change the measured size or decoded text',async()=>{
 const buffer=new ArrayBuffer(8,{maxByteLength:32});const bytes=new Uint8Array(buffer);bytes.set(new TextEncoder().encode('original'));const expected=sha(bytes);
 const pending=unitInput257('unit.txt',buffer);buffer.resize(2);bytes.fill(88);
 const result=await pending;assert.equal(result.source.sha256,expected);assert.equal(result.text,'original');assert.equal(result.source.bytes,8);
});
