"use strict";
const {createHash} = require("node:crypto");
const {setTimeout: delay} = require("node:timers/promises");
const {loadModel} = require("./model");

class ContributorApi {
  constructor(url, key, fetcher = fetch) {
    this.url = new URL(url);
    this.key = key;
    this.device = createHash("sha256").update(key).digest("hex").slice(0,32);
    this.fetcher = fetcher;
  }
  async authenticated(path, body) {
    const headers = {"X-Pimedia-Acoustic-Key":this.key};
    if (body !== undefined) Object.assign(headers, {"X-Requested-With":"pmw", "Content-Type":"application/json"});
    const response = await this.fetcher(new URL(path, this.url), {
      method:body === undefined ? "GET" : "POST", headers,
      body:body === undefined ? undefined : JSON.stringify(body),
      redirect:"error", signal:AbortSignal.timeout(60000)
    });
    if (!response.ok) throw Error(`API PiMedia (${response.status})`);
    return response;
  }
  async next() {
    return (await this.authenticated("/api/acoustic/v4/next", {})).json();
  }
  async passage(job, fields) {
    return (await this.authenticated("/api/acoustic/v4/passage", {
      song:job.song, token:job.token, index:job.passage, device:this.device, ...fields
    })).json();
  }
  async sample(job) {
    const query = new URLSearchParams({id:job.song, token:job.token, sample:job.passage});
    return Buffer.from(await (await this.authenticated("/api/acoustic/audio?" + query)).arrayBuffer());
  }
}

function pcmSamples(pcm, length) {
  if (!pcm.length || pcm.length % 2) throw Error("Extrait PCM invalide");
  const samples = new Float32Array(length);
  for (let i=0; i<Math.min(length,pcm.length/2); i++) samples[i] = pcm.readInt16LE(i*2)/32768;
  return samples;
}

async function contribute(api, model, stopped) {
  let task = await api.next();
  while (["work","more"].includes(task.status)) {
    const job = task.job;
    try {
      if (stopped()) return (await api.passage(job,{release:true})).status;
      const seconds = Math.min(task.seconds, job.duration-job.passage*task.interval);
      if (seconds <= 0) return (await api.passage(job,{vector:null,retry:true})).status;
      let samples;
      try { samples = pcmSamples(await api.sample(job), Math.ceil(seconds*model.rate)); }
      catch (_) { return (await api.passage(job,{vector:null,retry:true})).status; }
      if (stopped()) return (await api.passage(job,{release:true})).status;
      const details = await model.analyse(samples);
      task = await api.passage(job,{duration:job.duration,...details});
    } catch (error) {
      await api.passage(job,{release:true}).catch(()=>{});
      throw error;
    }
  }
  return task.status;
}

async function main() {
  const {ACOUSTIC_URL, ACOUSTIC_KEY} = process.env;
  if (!ACOUSTIC_URL || !ACOUSTIC_KEY) throw Error("Configurer ACOUSTIC_URL et ACOUSTIC_KEY");
  const api = new ContributorApi(ACOUSTIC_URL, ACOUSTIC_KEY);
  const model = await loadModel();
  let stopped = false;
  const shutdown = new AbortController();
  for (const signal of ["SIGTERM","SIGINT"]) process.on(signal,()=>{stopped=true;shutdown.abort();});
  while (!stopped) {
    let pause = 30;
    try {
      const status = await contribute(api,model,()=>stopped);
      console.log(`Analyse acoustique : ${status}`);
      if (status === "saved") pause = 0;
      if (status === "complete" || status === "storage_full") pause = 300;
    } catch (error) {
      console.error(`Analyse interrompue : ${error.message}`);
      pause = 300;
    }
    if (!stopped && pause) await delay(pause*1000,undefined,{signal:shutdown.signal}).catch(()=>{});
  }
}

module.exports = {ContributorApi, contribute, pcmSamples};
if (require.main === module) main().catch(error=>{console.error(error.message);process.exitCode=1;});
