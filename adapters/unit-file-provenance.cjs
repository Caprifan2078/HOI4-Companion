'use strict';
const {mapSha256:unitSha257}=require('../src/map-snapshot.cjs');
// Same bounded provenance rules as the local UI257 audit. No game files committed.
async function unitInput257(file,buffer){
 if(typeof file!=='string'||!file.trim()||file.length>255||/[\u0000-\u001f\u007f]/u.test(file)||!(buffer instanceof ArrayBuffer)||buffer.byteLength>8*1024*1024)throw Error('Некорректный исходный файл');
 // Own a stable snapshot before yielding to asynchronous WebCrypto.
 const bytes=new Uint8Array(buffer).slice();let digest;
 if(globalThis.crypto?.subtle){try{const d=await crypto.subtle.digest('SHA-256',bytes);digest=Array.from(new Uint8Array(d),v=>v.toString(16).padStart(2,'0')).join('');}catch{digest=unitSha257(bytes)}}else digest=unitSha257(bytes);
 let text,encoding='utf-8';try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}catch{encoding='windows-1252';text=new TextDecoder(encoding).decode(bytes)}
 return {text,source:{file,bytes:bytes.byteLength,sha256:'sha256:'+digest,encoding}};
}
function manifest257(value){
  if(value===undefined||value===null)return null;
  if(!Array.isArray(value)||!value.length||value.length>300)throw Error('Некорректный список исходных файлов');
  let total=0;const rows=Array.from({length:value.length},(_,i)=>{
   const x=value[i];
   if(!x||typeof x!=='object'||Array.isArray(x)||typeof x.file!=='string'||!x.file.trim()||x.file.length>255||/[\u0000-\u001f\u007f]/u.test(x.file)||!Number.isSafeInteger(x.bytes)||x.bytes<0||x.bytes>8*1024*1024||typeof x.sha256!=='string'||!/^sha256:[a-f0-9]{64}$/.test(x.sha256)||!['utf-8','windows-1252'].includes(x.encoding))throw Error('Некорректная запись исходного файла');
   total+=x.bytes;return Object.freeze({file:x.file,bytes:x.bytes,sha256:x.sha256,encoding:x.encoding});
  });if(total>64*1024*1024)throw Error('Превышен суммарный размер исходных файлов');return Object.freeze(rows);
}
module.exports={unitInput257,manifest257};
