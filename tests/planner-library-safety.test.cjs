'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../adapters/planner-library-store.js','utf8');
const factory=vm.runInThisContext(source+'\nplannerLibrary');
const project=JSON.stringify({schema:'hoi4-planner-project-v1',front:{},network:{nodes:[],routes:[]}});
const item={name:'A',text:project};
function fixture(raw){let state=raw,writes=0;const api={getItem:()=>state,setItem:(_,v)=>{state=v;writes++}};return {api,raw:()=>state,writes:()=>writes,port:()=>factory(()=>api,()=>true)};}
let request=0;const msg=(action,fields={})=>({type:'planner-library',request:++request,action,...fields});
for(const [name,envelope] of [
 ['v1 containing trash',{version:1,items:[item],trash:{name:'B',text:project}}],
 ['unknown root metadata',{version:1,items:[item],future:{notes:'keep'}}],
 ['unknown item metadata',{version:1,items:[{...item,notes:'keep'}]}],
 ['unknown trash metadata',{version:2,items:[item],trash:{name:'B',text:project,notes:'keep'}}]
])test(name+' remains recoverable and read-only',()=>{const raw=JSON.stringify(envelope),x=fixture(raw),p=x.port();const r=p(msg('read'));assert.equal(r.ok,true);assert.ok(r.damaged>0);assert.deepEqual(r.items,[item]);assert.equal(r.rawBackup,raw);for(const action of ['add','rename','remove','restore','purge','merge'])assert.equal(p(msg(action,{name:'C',oldName:'A',text:project,items:[{name:'D',text:project}]})).ok,false);assert.equal(x.raw(),raw);assert.equal(x.writes(),0)});
test('merge with unknown metadata refuses silent truncation',()=>{const x=fixture(null),p=x.port();p(msg('read'));assert.equal(p(msg('merge',{items:[{...item,notes:'keep'}]})).ok,false);assert.equal(x.raw(),null);assert.equal(x.writes(),0)});
test('valid v1/v2 remain writable and project payload bytes are opaque',()=>{const x=fixture(null),p=x.port();assert.equal(p(msg('read')).trash,null);const text=JSON.stringify({...JSON.parse(project),extension:{notes:'keep'}});assert.equal(p(msg('add',{name:'A',text})).ok,true);assert.equal(p(msg('remove',{name:'A'})).ok,true);assert.equal(p(msg('read')).trash.text,text);assert.equal(p(msg('restore')).ok,true);assert.equal(p(msg('read')).items[0].text,text)});
