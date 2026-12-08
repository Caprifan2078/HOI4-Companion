/* One bounded search across explicitly typed game places. Pure, offline. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.HOI4MapSearch=api})(globalThis,()=>{
'use strict';
const normalize=s=>String(s??'').normalize('NFKC').toLowerCase().replace(/ё/g,'е').trim();
const queryKey=s=>{const q=normalize(s);return /^\d{1,9}$/.test(q)?String(Number(q)):q};
const order={country:0,city:1,state:2,province:3};
function find(rows,query,limit=60){const q=queryKey(query);if(!q||q.length>160)return {total:0,rows:[]};if(!Number.isInteger(limit)||limit<1||limit>100)throw Error('Invalid search limit');const found=[];for(const row of rows){let rank=Infinity;for(const name of [row.label,...(row.aliases||[])]){const n=normalize(name);if(n===q)rank=0;else if(n.startsWith(q))rank=Math.min(rank,1);else if(n.includes(q))rank=Math.min(rank,2);}if(rank!==Infinity&&(!/^\d+$/.test(q)||rank===0))found.push({row,rank});}found.sort((a,b)=>a.rank-b.rank||(order[a.row.kind]??9)-(order[b.row.kind]??9)||(b.row.score||0)-(a.row.score||0)||String(a.row.key).localeCompare(String(b.row.key),'en'));return {total:found.length,rows:found.slice(0,limit).map(x=>x.row)};}
return Object.freeze({find,queryKey});
});
