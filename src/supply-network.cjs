'use strict';
// Abstract, directed capacity network. All values use the same user-defined unit.
// This is not a reconstruction of HOI4's internal supply algorithm.
function solveSupplyNetwork(input){
  const validId=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,48}$/.test(x);
  const q=x=>{if(typeof x!=='number'||!Number.isFinite(x)||x<0||x>100000||Math.abs(x*1000-Math.round(x*1000))>1e-6)throw new RangeError('Invalid capacity/demand');return Math.round(x*1000)};
  if(!input||!Array.isArray(input.nodes)||!Array.isArray(input.routes)||input.nodes.length<1||input.nodes.length>100||input.routes.length>500)throw new RangeError('Network limits: 1–100 nodes, 0–500 routes');
  const ids=new Map(),nodes=input.nodes.map((n,i)=>{if(!n||!validId(n.id)||ids.has(n.id))throw new Error('Invalid or duplicate node ID');ids.set(n.id,i);return {id:n.id,s:q(n.supply??0),d:q(n.demand??0)}});
  const routeIds=new Set(),routes=input.routes.map(r=>{if(!r||!validId(r.id)||routeIds.has(r.id)||!ids.has(r.from)||!ids.has(r.to)||r.from===r.to)throw new Error('Invalid route ID or endpoints');routeIds.add(r.id);return {id:r.id,from:r.from,to:r.to,c:q(r.capacity)}});
  const N=nodes.length,S=N,T=N+1,g=Array.from({length:N+2},()=>[]);
  function edge(u,v,c){const a={to:v,rev:g[v].length,left:c,cap:c},b={to:u,rev:g[u].length,left:0,cap:0};g[u].push(a);g[v].push(b);return a}
  const sources=nodes.map((n,i)=>edge(S,i,n.s)),sinks=nodes.map((n,i)=>edge(i,T,n.d));
  const links=routes.map(r=>edge(ids.get(r.from),ids.get(r.to),r.c));
  let total=0;
  function search(){const prev=Array(N+2).fill(-1),via=Array(N+2).fill(-1),queue=[S];prev[S]=S;for(let h=0;h<queue.length;h++){const u=queue[h];for(let k=0;k<g[u].length;k++){const e=g[u][k];if(e.left>0&&prev[e.to]===-1){prev[e.to]=u;via[e.to]=k;queue.push(e.to)}}}return {prev,via}}
  let cut;
  while(true){const {prev,via}=search();if(prev[T]===-1){cut=prev;break}let amount=Infinity;for(let v=T;v!==S;v=prev[v])amount=Math.min(amount,g[prev[v]][via[v]].left);for(let v=T;v!==S;v=prev[v]){const e=g[prev[v]][via[v]];e.left-=amount;g[v][e.rev].left+=amount}total+=amount}
  const out=x=>x/1000, flow=e=>e.cap-e.left;
  const totalDemand=nodes.reduce((s,n)=>s+n.d,0),totalSupply=nodes.reduce((s,n)=>s+n.s,0);
  const nodeResults=nodes.map((n,i)=>({id:n.id,supply:out(n.s),usedSupply:out(flow(sources[i])),demand:out(n.d),delivered:out(flow(sinks[i])),shortfall:out(n.d-flow(sinks[i]))}));
  const routeResults=routes.map((r,i)=>({id:r.id,from:r.from,to:r.to,capacity:out(r.c),flow:out(flow(links[i])),remaining:out(links[i].left),cut:cut[ids.get(r.from)]!==-1&&cut[ids.get(r.to)]===-1}));
  const cutSources=nodes.filter((n,i)=>n.s>0&&cut[i]===-1).map(n=>n.id),cutDemands=nodes.filter((n,i)=>n.d>0&&cut[i]!==-1).map(n=>n.id);
  return {totalSupply:out(totalSupply),totalDemand:out(totalDemand),delivered:out(total),shortfall:out(totalDemand-total),nodes:nodeResults,routes:routeResults,cutSources,cutDemands};
}
module.exports={solveSupplyNetwork};
