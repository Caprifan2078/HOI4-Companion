'use strict';
// Strict, single-member ordinary ZIP wrapper; not a native HOI4 binary decoder.
const saveContainerLimit=64*1024*1024;
const saveCrcTable=Uint32Array.from({length:256},(_,i)=>{for(let j=0;j<8;j++)i=(i>>>1)^((i&1)?0xedb88320:0);return i>>>0});
function saveCrc32(bytes){let c=0xffffffff;for(const b of bytes)c=(c>>>8)^saveCrcTable[(c^b)&255];return (c^0xffffffff)>>>0;}
async function unpackSaveContainer(bytes){
  if(!(bytes instanceof Uint8Array)||bytes.length>saveContainerLimit)throw Error('Лимит файла 64 МиБ');
  if(bytes[0]!==80||bytes[1]!==75)return {bytes,format:'plain',member:null};
  const fail=msg=>{throw Error('ZIP: '+msg)};
  if(bytes.length<22)fail('повреждённый архив');
  const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),u16=i=>v.getUint16(i,true),u32=i=>v.getUint32(i,true);
  let end=-1;for(let i=bytes.length-22;i>=Math.max(0,bytes.length-65557);i--)if(u32(i)===0x06054b50&&i+22+u16(i+20)===bytes.length){end=i;break;}
  if(end<0)fail('нет центрального каталога');
  if(u16(end+4)||u16(end+6)||u16(end+8)!==1||u16(end+10)!==1)fail('поддерживается только один файл без отдельных метаданных или томов');
  const off=u32(end+16),size=u32(end+12);
  if(off+size!==end||size<46||u32(off)!==0x02014b50)fail('неверный каталог');
  const flags=u16(off+8),method=u16(off+10),crc=u32(off+16),compressed=u32(off+20),expanded=u32(off+24),nameLen=u16(off+28),extraLen=u16(off+30),commentLen=u16(off+32),local=u32(off+42);
  if((flags&~0x806)!==0||![0,8].includes(method)||u16(off+34)!==0||local!==0)fail('шифрование, потоковые дескрипторы или нестандартный формат не поддерживаются');
  if(46+nameLen+extraLen+commentLen!==size||nameLen<1||nameLen>256||expanded>saveContainerLimit||compressed>saveContainerLimit)fail('размер или структура вне лимита');
  const nameBytes=bytes.subarray(off+46,off+46+nameLen);if(nameBytes.some(b=>b<32||b>126))fail('имя должно быть ASCII');
  const name=String.fromCharCode(...nameBytes);
  if(!/^(?:gamestate|[A-Za-z0-9 _.-]+\.(?:hoi4|txt))$/i.test(name)||name.includes('..'))fail('ожидается gamestate или один текстовый файл .hoi4/.txt без путей');
  if(off<30||u32(0)!==0x04034b50||u16(6)!==flags||u16(8)!==method||u32(14)!==crc||u32(18)!==compressed||u32(22)!==expanded||u16(26)!==nameLen)fail('локальный заголовок не совпадает с каталогом');
  const start=30+nameLen+u16(28);if(start+compressed!==off||!nameBytes.every((b,i)=>bytes[30+i]===b))fail('границы или имя файла не совпадают');
  const payload=bytes.subarray(start,off);let out;
  if(method===0){if(compressed!==expanded)fail('размер не совпадает');out=payload.slice();}
  else{
    if(typeof DecompressionStream!=='function')fail('браузер не поддерживает распаковку Deflate');
    let reader;try{reader=new Blob([payload]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();}catch{fail('браузер не поддерживает Deflate Raw');}
    out=new Uint8Array(expanded);let pos=0;
    try{while(true){const {done,value}=await reader.read();if(done)break;if(value.length>expanded-pos)fail('распакованный размер превышает заявленный');out.set(value,pos);pos+=value.length;}if(pos!==expanded)fail('распакованный размер не совпадает');}catch(e){try{await reader.cancel()}catch{}fail('ошибка распаковки: '+String(e.message||e).slice(0,160));}finally{reader.releaseLock();}
  }
  if(saveCrc32(out)!==crc)fail('контрольная сумма CRC32 не совпадает');
  return {bytes:out,format:method===0?'zip-stored':'zip-deflate',member:name};
}
module.exports={unpackSaveContainer,saveCrc32};
