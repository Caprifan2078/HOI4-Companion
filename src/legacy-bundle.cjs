'use strict';
// Recognize only exact known suffixes; do not strip arbitrary HTML marker ranges.
// Entries and hash implementation are trusted build-time inputs, never user data.
function matchKnownBundle(bytes,entries,hash){
  if(!(bytes instanceof Uint8Array))throw Error('Expected bytes');
  for(const entry of entries){
    if(bytes.length<=entry.size)continue;
    const candidate=bytes.subarray(bytes.length-entry.size);
    const marker=new TextEncoder().encode('\n'+entry.marker);
    if(marker.length<=candidate.length&&marker.every((v,i)=>candidate[i]===v)&&hash(candidate)===entry.sha256)return {bundle:entry.bundle,size:entry.size};
  }
  return null;
}
module.exports={matchKnownBundle};
