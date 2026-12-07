const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const api=require('./integrator.js');
const local=path.join(__dirname,'planner-module.html'),modulePath=fs.existsSync(local)?local:path.join(__dirname,'../planner-ui/HOI4_Frontage_Planner.html');
const base=Buffer.from('\ufeff<!doctype html>\r\n<html><head><title>HOI4 UI238 synthetic</title></head><body>Пример</body></html>');
test('current reproducible source build embeds exact planner bytes and restores source',()=>{const merged=api.merge(base);assert.equal(api.info(merged).bundle,'planner-0.26');assert.deepEqual(Buffer.from(api.restore(merged)),base);const payload=Buffer.from(merged).toString('utf8').match(/atob\('([A-Za-z0-9+/=]+)'\)/)[1];assert.deepEqual(Buffer.from(payload,'base64'),fs.readFileSync(modulePath));assert.throws(()=>api.merge(merged));});
