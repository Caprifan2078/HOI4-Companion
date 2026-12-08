/* One worker per import; caller terminates it on cancellation or completion. */
self.onmessage=async({data})=>{try{
 const {files,states,locales,colorFile}=data,C=self.HOI4StateReader,V=self.HOI4VictoryPoints;
 const check=(f,limit)=>f instanceof Blob&&f.size<=limit;
 if(!Array.isArray(files)||files.length!==4)throw Error('Нужны ровно четыре файла карты');
 const names=['definition.csv','railways.txt','supply_nodes.txt','provinces.bmp'],by=new Map();for(const f of files){if(!names.includes(f.name.toLowerCase())||by.has(f.name.toLowerCase()))throw Error('Неожиданный или повторяющийся файл карты');by.set(f.name.toLowerCase(),f)}
 for(const name of names)if(!check(by.get(name),name==='provinces.bmp'?bitmapMaxBytes:16*1024*1024))throw Error('Размер файла превышает лимит: '+name);
 if(!Array.isArray(states)||states.length>C.MAX_FILES||states.some(f=>!check(f,C.MAX_FILE))||states.reduce((s,f)=>s+f.size,0)>C.MAX_TOTAL)throw Error('Лимит файлов областей: 4096 / 512 КиБ / 48 МиБ');
 if(!Array.isArray(locales)||locales.length>16||locales.some(f=>!check(f,8*1024*1024))||locales.reduce((s,f)=>s+f.size,0)>16*1024*1024)throw Error('Лимит файлов локализации: 16 МиБ суммарно');
 if(colorFile&&!check(colorFile,C.MAX_FILE))throw Error('Лимит файла цветов: 512 КиБ');
 const report=progress=>self.postMessage({progress}),read=async f=>C.decodeText(await f.arrayBuffer());
 report('Чтение сети…');const map=importStartingMap(...await Promise.all(names.slice(0,3).map(n=>read(by.get(n)))));
 report('Проверка растра…');const raster=scanProvinceBitmap(new Uint8Array(await by.get('provinces.bmp').arrayBuffer()),map.provinces);
 let political=null;
 if(states.length){const rows=[];for(let i=0;i<states.length;i++){const f=states[i];try{const tree=C.parse(await read(f)),row=C.stateFromTree(tree);row.victory=V.read(tree,row,C.day,C.dates);rows.push(row)}catch(e){throw Error(f.name+': '+String(e.message||e).slice(0,200))}if(i%50===0)report('Области: '+(i+1)+' / '+states.length)}const base=C.combine(rows,map.provinces),loc=new Map(),vpNames=new Map(),locAliases=new Map(),vpAliases=new Map();
 function merge(values,primary,aliases){for(const [key,value] of values){if(!primary.has(key)){primary.set(key,value);continue;}if(primary.get(key)===value)continue;let list=aliases.get(key);if(!list)aliases.set(key,list=[]);if(list.length<4&&!list.includes(value))list.push(value);}}
 // Prefer Russian files, then English, then other selected files. First label wins.
 const rank=f=>/russian/i.test(f.name)?0:/english/i.test(f.name)?1:2;
 for(const f of [...locales].sort((a,b)=>rank(a)-rank(b))){const t=await read(f);merge(C.localization(t),loc,locAliases);merge(V.names(t),vpNames,vpAliases)}
 let colors=new Map(),colorWarning='';if(colorFile){try{const c=C.countryColors(await read(colorFile));colors=c.colors;if(c.ignored)colorWarning='Неподдерживаемые цвета: '+c.ignored}catch(e){colorWarning='Цвета не разобраны: '+String(e.message||e).slice(0,150)}}
 political={...base,loc,vpNames,locAliases,vpAliases,colors,colorWarning,victory:V.collect(rows,C.dates)};
 }
 report('Подготовка карты…');self.postMessage({result:{map,raster,political}},[raster.bytes.buffer]);
}catch(e){self.postMessage({error:String(e.message||e).slice(0,400)})}};
