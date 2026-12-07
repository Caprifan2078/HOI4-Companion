// Generated worker uses the same parser and ZIP decoder as the tested Node core.
self.onmessage=async({data})=>{try{
  const {mode,files,identity,declared}=data;
  if(!['inspect','compare'].includes(mode)||!Array.isArray(files)||files.length!==2)throw Error('Некорректная задача');
  const result=[];
  for(let i=0;i<files.length;i++){
    const f=files[i];if(!f||f.size>64*1024*1024)throw Error('Выберите два файла до 64 МиБ каждый');
    self.postMessage({progress:i===0?'Чтение первого сохранения…':'Чтение второго сохранения…'});
    const item=await unpackSaveContainer(new Uint8Array(await f.arrayBuffer()));
    const parsed=mode==='inspect'?{audit:inspectRawSave(item.bytes,declared.encoding)}:prepareRawSnapshot(item.bytes,identity,declared);
    parsed.audit.container=item.format;parsed.audit.member=item.member;result.push(parsed);
  }
  self.postMessage({result:mode==='inspect'?result.map(x=>x.audit):combineRawSnapshots(...result)});
}catch(e){self.postMessage({error:String(e.message||e).slice(0,512)})}};
