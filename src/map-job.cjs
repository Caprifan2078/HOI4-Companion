'use strict';
const {importStartingMap}=require('./map-import.cjs');
const {readProvinceBitmapData}=require('./province-bitmap.cjs');
function compactBitmapDefinitions(provinces){
  if(!(provinces instanceof Map)||!provinces.size||provinces.size>100000)throw Error('Invalid province definitions');
  return new Map([...provinces].map(([id,p])=>[id,{rgb:p.rgb}]));
}
// Map and bitmap jobs are local, bounded and return structured-cloneable data.
async function runMapJob({mode,files,provinces},progress=()=>{}){
  if(!['map','bitmap'].includes(mode)||!Array.isArray(files)||files.length!==(mode==='map'?3:1))throw Error('Некорректная задача карты');
  const limit=(mode==='map'?16:100)*1024*1024;
  if(files.some(f=>!(f instanceof Blob)||f.size>limit))throw Error(mode==='map'?'Лимит 16 МиБ на файл.':'Лимит 100 МиБ.');
  if(mode==='map'){
    const texts=[];for(let i=0;i<files.length;i++){progress('Чтение файла '+(i+1)+' из 3…');texts.push(new TextDecoder('utf-8',{fatal:true}).decode(await files[i].arrayBuffer()));}
    progress('Проверка провинций и железных дорог…');return importStartingMap(...texts);
  }
  progress('Чтение BMP…');const bytes=new Uint8Array(await files[0].arrayBuffer());progress('Анализ цветовых областей…');return readProvinceBitmapData(bytes,provinces);
}
module.exports={compactBitmapDefinitions,runMapJob};
