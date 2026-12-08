'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {manifest257}=require('../adapters/unit-file-provenance.cjs');
const good={file:'a.txt',bytes:12,sha256:'sha256:'+'a'.repeat(64),encoding:'utf-8'};
test('sparse manifests are rejected before serialization',()=>{
 for(const rows of [Array(1),[good,,good],Array(300)])assert.throws(()=>manifest257(rows),/Некорректная запись/);
});
test('dense manifests preserve input order and freeze all rows',()=>{
 const second={...good,file:'b.txt'};const result=manifest257([second,good]);assert.deepEqual(result,[second,good]);assert.ok(Object.isFrozen(result));assert.ok(result.every(Object.isFrozen));assert.notEqual(result[0],second);
});
test('manifest validation uses bounded indexed entries, not a supplied iterator',()=>{
 const rows=[good];rows[Symbol.iterator]=function*(){throw Error('iterator must not run')};assert.deepEqual(manifest257(rows),[good]);
});
