const test=require('node:test'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const {matchKnownBundle:match}=require('./legacy-bundle.cjs');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const suffix=Buffer.from('\n<!-- exact -->\n<script>test()</script>'),entry={bundle:'test',size:suffix.length,marker:'<!-- exact -->\n',sha256:hash(suffix)},base=Buffer.from('original'),joined=Buffer.concat([base,suffix]);
test('matches exact trailing known bytes and returns offset length',()=>{assert.deepEqual(match(joined,[entry],hash),{bundle:'test',size:suffix.length});assert.equal(match(suffix,[entry],hash),null);assert.equal(match(base,[entry],hash),null)});
test('does not trust marker alone, partial, appended or altered suffix',()=>{let changed=Buffer.from(joined);changed[changed.length-2]^=1;for(const b of [changed,joined.subarray(0,-1),Buffer.concat([joined,Buffer.from(' ')]),Buffer.concat([base,Buffer.from('\n<!-- exact -->\n')])])assert.equal(match(b,[entry],hash),null)});
test('works on subarray without reading unrelated backing bytes',()=>{const wrapped=Buffer.concat([base,joined,base]);assert.deepEqual(match(wrapped.subarray(base.length,base.length+joined.length),[entry],hash),{bundle:'test',size:suffix.length});assert.throws(()=>match('not bytes',[entry],hash));});
