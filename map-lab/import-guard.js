// A single transaction lease across folder, state-only and four-file imports.
// Independent map navigation and calculations are not blocked.
function makeMapImportGuard(doc){
 const ids=['mapFolderFiles','mapFolderLoad','mapFolderCancel','stateFiles','stateLoad','stateCancel','mapBundleFiles','mapBundleLoad','mapBundleCancel','mapQuickDemo','mapVersion','mapMods','mapDef','mapRails','mapHubs','mapLoad','mapCancel','mapDemo','mapClear','bitmapFile','bitmapLoad','bitmapCancel','bitmapDemo','bitmapClear','mapPackFile','mapPackLoad','mapPackCancel','mapPackSave'];
 const protectedIds=new Set(ids);let active=null;
 function block(e){const target=e.target?.closest?.('[id]');if(!active||!target||!protectedIds.has(target.id)||active.allowed.has(target.id))return;e.preventDefault();e.stopImmediatePropagation();}
 for(const name of ['click','input','change'])doc.addEventListener(name,block,true);
 function acquire(allowed){if(active)return null;const token=Symbol('map-import'),keep=new Set(allowed),old=new Map();active={token,allowed:keep,old};for(const id of ids){const el=doc.getElementById(id);if(!el||keep.has(id))continue;old.set(el,el.disabled);el.disabled=true;el.setAttribute('data-import-locked','true');}return token;}
 function release(token){if(active?.token!==token)return false;const {old}=active;active=null;for(const [el,disabled] of old){el.disabled=disabled;el.removeAttribute('data-import-locked');}return true;}
 return Object.freeze({acquire,release,busy:()=>!!active});
}
const mapImportGuard=makeMapImportGuard(document);
