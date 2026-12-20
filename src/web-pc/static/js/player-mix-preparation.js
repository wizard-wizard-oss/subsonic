"use strict";
// Prépare au maximum deux transitions à l'avance, une seule analyse locale à la fois.
const mixWorkerUrl=new URL("/static/acoustic/transition-worker.js",document.baseURI);
if (document.currentScript) {
  const version=new URL(document.currentScript.src).searchParams.get("v");
  if (version) mixWorkerUrl.searchParams.set("v",version);
}
class PlayerMixPreparation {
  constructor(player) {
    this.player=player;
    this.attempts=new WeakMap();
    this.pending=null;
  }

  reset() {
    this.cancel();
    this.attempts=new WeakMap();
  }

  planFor(source,target) {
    if (!source || !target || source.ext || target.ext) return null;
    return this.player.mixTransitions.find(plan=>plan.source===String(source.id) && plan.target===String(target.id));
  }

  valid(job) {
    const player=this.player,index=player.queue.indexOf(job.source);
    return this.pending===job && player.analysisReady() && player.repeat!=="one" && App.user?.id===job.owner && App.can("stream") &&
      index>=player.index && index<=player.index+1 && player.queue[index+1]===job.target &&
      player.mixTransitions.includes(job.plan) && !(player.mixFade && index===player.index);
  }

  cancelIfObsolete() {
    if (this.pending && !this.valid(this.pending)) this.cancel();
  }

  cancel() {
    const job=this.pending;
    if (!job) return;
    this.pending=null;
    job.controller.abort();
    if (job.stopWorker) job.stopWorker();
    if (!job.done) this.attempts.delete(job.plan);
  }

  update() {
    this.cancelIfObsolete();
    const player=this.player;
    if (this.pending || typeof Worker==="undefined" || !player.analysisReady() || player.repeat==="one" || !App.can("stream")) return;
    for (let index=player.index;index<=player.index+1;index++) {
      if (index===player.index && player.duration-player.position<20) continue;
      const source=player.queue[index],target=player.queue[index+1],plan=this.planFor(source,target);
      if (!plan || (this.attempts.get(plan)?.next || 0)>Date.now()) continue;
      const tries=this.attempts.get(plan)?.tries || 0;
      this.attempts.set(plan,{tries:tries+1,next:Infinity});
      const job={source,target,plan,owner:App.user.id,controller:new AbortController(),tries:tries+1};
      this.pending=job;
      this.prepare(job);
      return;
    }
  }

  async probe(job,source,target,offset,extended) {
    const data=await App.api.post("/api/acoustic/transition",{source:String(source.id),target:String(target.id),
      offset,client:true,extended},{signal:job.controller.signal});
    if (!this.valid(job) || data.status!=="ready") return {status:data.status || "unavailable"};
    return this.calculate(job,data);
  }

  async inspect(job,source,target,offset) {
    let result=await this.probe(job,source,target,offset,false);
    if (this.valid(job) && ["uncertain","incompatible"].includes(result.status)) {
      const position=Number.isFinite(result.suggestedOffset)?result.suggestedOffset:offset;
      result=await this.probe(job,source,target,position,true);
    }
    return result;
  }

  calculate(job,data) {
    return new Promise(resolve=>{
      let worker;
      try {worker=new Worker(mixWorkerUrl.href);}
      catch (_) {resolve({status:"unavailable"});return;}
      const finish=result=>{
        clearTimeout(timer);
        job.stopWorker=null;
        worker.terminate();
        resolve(result);
      };
      const timer=setTimeout(()=>finish({status:"unavailable"}),8000);
      job.stopWorker=()=>finish({status:"unavailable"});
      worker.onmessage=event=>finish(event.data);
      worker.onerror=()=>finish({status:"unavailable"});
      worker.postMessage(data);
    });
  }

  aligned(result,source,target) {
    const plan=Player.validTransitions([result.transition])[0];
    return result.status==="aligned" && plan?.aligned && plan.source===String(source.id) && plan.target===String(target.id)
      ? plan : null;
  }

  replace(job,plan) {
    job.done=true;
    this.attempts.set(plan,{next:Infinity});
    this.player.mixTransitions=this.player.mixTransitions.map(item=>item===job.plan ? plan : item);
    job.plan=plan;
    App.bus.emit("mix-plan",this.player);
  }

  async alternative(job) {
    const player=this.player,index=player.queue.indexOf(job.source),following=player.queue[index+2];
    const nextPlan=this.planFor(job.target,following);
    if (!nextPlan) return false;
    let result;
    try {result=await this.inspect(job,job.source,following,nextPlan.offset || 0);}
    catch (_) {return false;}
    const plan=this.aligned(result,job.source,following);
    if (!plan || result.textureCompatible!==true || !this.valid(job) || player.queue[player.queue.indexOf(job.source)+2]!==following) return false;
    if (player.current===job.source && (player.position>=plan.start-2 || Math.abs(player.duration-plan.sourceDuration)>=1)) return false;
    job.done=true;
    this.attempts.set(plan,{next:Infinity});
    player.mixTransitions=player.mixTransitions.filter(item=>item.source!==plan.source || item.target!==plan.target);
    player.mixTransitions.push(plan);
    player.removeAt(player.queue.indexOf(job.source)+1);
    App.toast(App.t("player.mix_skipped",{title:job.target.title}));
    return true;
  }

  async prepare(job) {
    try {
      const result=await this.inspect(job,job.source,job.target,job.plan.offset || 0);
      if (!this.valid(job)) return;
      const plan=this.aligned(result,job.source,job.target);
      if (plan) this.replace(job,plan);
      else if (result.status==="busy" && job.tries<2) {
        this.attempts.set(job.plan,{tries:job.tries,next:Date.now()+7000});
      } else if (result.status==="incompatible") {
        const fallback=Player.validTransitions([result.transition])[0];
        this.replace(job,fallback?.style==="soft" ? fallback : this.player.softMixPlan(job.plan));
        await this.alternative(job);
      }
    } catch (_) { /* Le lecteur garde le plan initial si l'analyse supplémentaire échoue. */ }
    finally {
      if (this.pending===job) this.pending=null;
    }
  }
}
