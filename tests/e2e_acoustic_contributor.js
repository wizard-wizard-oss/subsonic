"use strict";
const assert = require("node:assert/strict");
const {contribute, pcmSamples, ContributorApi} = require("../src/web-pc/acoustic-contributor/contributor");

async function run() {
  const pcm = Buffer.alloc(4);
  pcm.writeInt16LE(-32768, 0);
  pcm.writeInt16LE(16384, 2);
  assert.deepEqual(Array.from(pcmSamples(pcm, 3)), [-1, .5, 0]);
  const job = {song:"song", token:"lease", passage:2, duration:65};
  const calls = [];
  const api = {
    next: async () => ({status:"work", job, interval:30, seconds:5}),
    sample: async (current) => {calls.push(current.passage); return pcm;},
    passage: async (current, fields) => {calls.push([current.passage, fields]); return {status:fields.release ? "paused" : fields.vector===null ? "failed" : "saved"};}
  };
  const details = {vector:[1], tags:[2]};
  assert.equal(await contribute(api, {rate:16000, analyse:async samples=>{assert.equal(samples.length,80000);return details;}}, () => false), "saved");
  assert.deepEqual(calls, [2,[2, {duration:65,...details}]]);
  calls.length=0;
  assert.equal(await contribute(api, {rate:16000}, () => true), "paused");
  assert.deepEqual(calls, [[2,{release:true}]]);
  calls.length=0;
  assert.equal(await contribute(api, {rate:16000,analyse:async()=>{throw Error("model");}}, () => false).catch(e=>e.message), "model");
  assert.deepEqual(calls, [2,[2,{release:true}]]);
  const following = {song:"song",token:"lease",passage:3,duration:95};
  const processed=[];
  const sequential = {
    next:async()=>({status:"work",job:{...job,duration:95},interval:30,seconds:5}),
    sample:async current=>{processed.push(current.passage);return pcm;},
    passage:async current=>current.passage===2 ? {status:"more",job:following,interval:30,seconds:5} : {status:"saved"}
  };
  assert.equal(await contribute(sequential,{rate:16000,analyse:async()=>details},()=>false),"saved");
  assert.deepEqual(processed,[2,3]);
  calls.length=0;
  assert.equal(await contribute({...api,sample:async()=>{throw Error("PCM");}}, {rate:16000},()=>false),"failed");
  assert.deepEqual(calls,[[2,{vector:null,retry:true}]]);
  const requests=[];
  const client=new ContributorApi("http://web:8200", "secret", async (url,options)=>{
    requests.push([url.pathname,options]);
    return new Response(JSON.stringify({status:"waiting"}));
  });
  assert.equal((await client.next()).status,"waiting");
  assert.equal(requests[0][1].headers["X-Pimedia-Acoustic-Key"],"secret");
  assert.equal(requests[0][1].headers["X-Requested-With"],"pmw");
}
run().catch(error=>{console.error(error);process.exitCode=1;});
