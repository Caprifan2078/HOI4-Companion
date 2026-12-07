'use strict';
const fs=require('node:fs');
const crypto=require('node:crypto');
const path=require('node:path');
const api=require('./integrator.js');
const usage='Usage: node cli.cjs inspect INPUT | node cli.cjs merge|upgrade|restore INPUT OUTPUT';
function readBounded(path){
  const fd=fs.openSync(path,'r');
  try{
    const stat=fs.fstatSync(fd);
    if(!stat.isFile()||stat.size<1||stat.size>api.maxFileBytes)throw Error('Input must be a regular file within the size limit');
    const bytes=Buffer.alloc(stat.size);let pos=0;
    while(pos<bytes.length){const got=fs.readSync(fd,bytes,pos,bytes.length-pos,null);if(!got)throw Error('Input changed while reading');pos+=got;}
    if(fs.readSync(fd,Buffer.alloc(1),0,1,null)!==0||fs.fstatSync(fd).mtimeMs!==stat.mtimeMs)throw Error('Input changed while reading');
    return bytes;
  }finally{fs.closeSync(fd)}
}
function digest(b){return crypto.createHash('sha256').update(b).digest('hex')}
function run(args){
  const [command,input,output]=args;
  if(!['inspect','merge','upgrade','restore'].includes(command)||!input||args.length!==(command==='inspect'?2:3)||command!=='inspect'&&!output)throw Error(usage);
  const bytes=readBounded(input),info=api.info(bytes);
  if(command==='inspect')return {command,inputSha256:digest(bytes),...info};
  const result=api[command](bytes);
  // Refuse existing destination (including symlinks). Never replace the input.
  // The exclusive write also rejects another process creating the destination.
  // Publish only a fully written file, with an exclusive hard link in the
  // same destination directory. Unsupported filesystems fail closed.
  const tmp=fs.mkdtempSync(path.join(path.dirname(path.resolve(output)),'.hoi4-write-'));
  try{const staged=path.join(tmp,'output');const fd=fs.openSync(staged,'wx');
    try{fs.writeFileSync(fd,result);fs.fsyncSync(fd);}finally{fs.closeSync(fd)}
    fs.linkSync(staged,output);
  }finally{fs.rmSync(tmp,{recursive:true,force:true})}
  return {command,inputSha256:digest(bytes),outputSha256:digest(result),outputBytes:result.length};
}
if(require.main===module){try{console.log(JSON.stringify(run(process.argv.slice(2)),null,2))}catch(e){console.error(e.message);process.exitCode=1;}}
module.exports={run};
