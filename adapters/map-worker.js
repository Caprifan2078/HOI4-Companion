self.onmessage=async({data})=>{try{
  const result=await runMapJob(data,progress=>self.postMessage({progress}));
  self.postMessage({result},data.mode==='bitmap'?[result.bytes.buffer,result.rgba.buffer]:[]);
}catch(e){self.postMessage({error:String(e.message||e).slice(0,512)})}};
