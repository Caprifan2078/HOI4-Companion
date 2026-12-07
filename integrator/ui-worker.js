// Retain the validated file in this isolated worker until selection changes.
let bytes=null;
self.onmessage=async({data})=>{try{
 const api=HOI4Integrator,op=data.op;
 if(op==='inspect'){
   bytes=null;const f=data.file;if(!(f instanceof Blob)||f.size<1||f.size>api.maxFileBytes)throw Error('Файл слишком большой или пустой');
   const b=new Uint8Array(await f.arrayBuffer()),info=api.info(b);bytes=b;self.postMessage({op,info});return;
 }
 if(!bytes||!['merge','upgrade','restore'].includes(op))throw Error('Сначала выберите и проверьте файл');
 const output=api[op](bytes);self.postMessage({op,output},[output.buffer]);
}catch(e){self.postMessage({op:data.op,error:String(e.message||e).slice(0,512)})}};
