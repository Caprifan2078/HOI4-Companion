self.onmessage=async({data})=>{try{
 const C=self.HOI4StateReader,V=self.HOI4VictoryPoints,{files,locales,definitions,colorFile}=data;
 if(!Array.isArray(files)||!files.length||files.length>C.MAX_FILES||files.some(f=>!(f instanceof Blob)||f.size>C.MAX_FILE)||files.reduce((s,f)=>s+f.size,0)>C.MAX_TOTAL)throw Error('Лимит файлов областей: 4096 / 512 КиБ / 48 МиБ');
 if(!Array.isArray(locales)||locales.length>16||locales.some(f=>!(f instanceof Blob)||f.size>8*1024*1024)||locales.reduce((s,f)=>s+f.size,0)>16*1024*1024)throw Error('Лимит файлов локализации');
 const rows=[];for(let i=0;i<files.length;i++){const f=files[i];try{const tree=C.parse(C.decodeText(await f.arrayBuffer())),row=C.stateFromTree(tree);row.victory=V.read(tree,row,C.day,C.dates);rows.push(row)}catch(e){throw Error(f.name+': '+String(e.message||e).slice(0,200))}if(i%50===0)self.postMessage({progress:`Области: ${i+1} / ${files.length}`})}
 const result=C.combine(rows,definitions),loc=new Map(),vpNames=new Map();for(const f of locales){const text=C.decodeText(await f.arrayBuffer());C.localization(text,loc);V.names(text,vpNames);}
 const victory=V.collect(rows,C.dates);
 let colors=new Map(),colorWarning=null,colorSource=null;
 if(colorFile){try{if(!(colorFile instanceof Blob)||colorFile.size>C.MAX_FILE)throw Error('Файл цветов превышает 512 КиБ');const parsed=C.countryColors(C.decodeText(await colorFile.arrayBuffer()));colors=parsed.colors;colorSource={name:colorFile.name,bytes:colorFile.size,recognized:colors.size,ignored:parsed.ignored};}catch(e){colorWarning='Не удалось разобрать цвета: '+String(e.message||e).slice(0,150)}}
 self.postMessage({result:{...result,loc,colors,colorSource,colorWarning,victory,vpNames}});
}catch(e){self.postMessage({error:String(e.message||e).slice(0,300)})}};
