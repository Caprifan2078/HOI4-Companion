'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const bind=vm.runInThisContext(fs.readFileSync(__dirname+'/gestures.js','utf8')+'\nbindMapGestures');
function fixture(){
 const handlers=new Map(),transforms=[],picks=[],classes=new Set(),captures=[];let active=true,resets=0;
 const canvas={addEventListener:(name,fn)=>handlers.set(name,fn),getBoundingClientRect:()=>({left:0,top:0,width:200,height:100}),setPointerCapture:id=>captures.push(id),classList:{add:x=>classes.add(x),remove:x=>classes.delete(x)}};
 const clear=bind(canvas,{enabled:()=>active,transform:(...args)=>transforms.push(args),pick:(...args)=>picks.push(args),reset:()=>resets++});
 const send=(name,fields={})=>{let prevented=false;handlers.get(name)({pointerId:1,button:0,clientX:100,clientY:50,preventDefault:()=>{prevented=true},...fields});return prevented};
 return {send,clear,transforms,picks,classes,captures,disable:()=>{active=false},resets:()=>resets};
}
test('tap picks exact normalized point and clears drag state',()=>{const f=fixture();f.send('pointerdown');f.send('pointerup');assert.deepEqual(f.picks,[[.5,.5]]);assert.equal(f.transforms.length,0);assert.equal(f.classes.size,0)});
test('drag transforms during movement and does not pick on release',()=>{const f=fixture();f.send('pointerdown');f.send('pointermove',{clientX:140,clientY:60});assert.deepEqual(f.transforms,[[[.5,.5],[.7,.6],1]]);f.send('pointerup',{clientX:140,clientY:60});assert.equal(f.picks.length,0)});
test('pinch uses both non-primary pointers and never produces accidental tap',()=>{const f=fixture();f.send('pointerdown',{clientX:60});f.send('pointerdown',{pointerId:2,clientX:140,isPrimary:false});f.send('pointermove',{pointerId:2,clientX:180});assert.deepEqual(f.transforms,[[[.5,.5],[.6,.5],1.5]]);f.send('pointerup',{pointerId:2,clientX:180});f.send('pointerup',{clientX:60});assert.equal(f.picks.length,0)});
test('third pointer is ignored; cancel and lost capture cannot pick',()=>{const f=fixture();f.send('pointerdown',{clientX:60});f.send('pointerdown',{pointerId:2,clientX:140});f.send('pointerdown',{pointerId:3});f.send('pointermove',{pointerId:3,clientX:160});assert.deepEqual(f.captures,[1,2]);assert.equal(f.transforms.length,0);f.send('pointercancel',{pointerId:2});f.send('lostpointercapture');assert.equal(f.picks.length,0);assert.equal(f.classes.size,0)});
test('external reset invalidates pending gesture',()=>{const f=fixture();f.send('pointerdown');f.clear();f.send('pointerup');assert.equal(f.picks.length,0);assert.equal(f.classes.size,0)});
test('wheel is cursor anchored, bounded, and inactive map leaves default alone',()=>{const f=fixture();assert.equal(f.send('wheel',{clientX:40,clientY:75,deltaY:-100,deltaMode:0}),true);const [a,b,z]=f.transforms[0];assert.deepEqual(a,[.2,.75]);assert.deepEqual(a,b);assert.ok(z>1&&z<3);f.disable();assert.equal(f.send('wheel',{deltaY:10}),false);assert.equal(f.transforms.length,1)});
test('keyboard arrows, zoom, reset and pick are accessible',()=>{const f=fixture();for(const key of ['ArrowLeft','+','-','Home','Enter'])assert.equal(f.send('keydown',{key}),true);assert.deepEqual(f.transforms[0],[[.5,.5],[.7,.5],1]);assert.equal(f.transforms.length,3);assert.equal(f.resets(),1);assert.deepEqual(f.picks,[[.5,.5]]);assert.equal(f.send('keydown',{key:'Tab'}),false)});
