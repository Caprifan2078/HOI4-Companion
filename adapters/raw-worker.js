// Generated worker uses the same parser, decoder and comparison as the Node tests.
self.onmessage=async({data})=>{try{
  self.postMessage({result:await (['identity','snapshot'].includes(data.mode)?runSnapshotJob:runCampaignJob)(data,progress=>self.postMessage({progress}))});
}catch(e){self.postMessage({error:String(e.message||e).slice(0,512)})}};
