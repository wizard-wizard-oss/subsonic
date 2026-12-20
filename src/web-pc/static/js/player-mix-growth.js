"use strict";
// Complète les signatures de la file et prolonge sa fin uniquement après une mesure validée.
class PlayerMixGrowth {
  constructor(player) {
    this.player=player;
    this.context=null;
    this.job=null;
  }

  reset(options=null) {
    this.cancel();
    this.context=options ? {...options,enrichment:[...options.enrichment],reserve:[...options.reserve],expected:this.ids()} : null;
  }

  ids() {return this.player.queue.map(song=>String(song.id));}

  valid(context) {
    return this.context===context && this.player.playing && App.can("stream") &&
      this.ids().join("\n")===context.expected.join("\n");
  }

  update() {
    const context=this.context,player=this.player;
    if (this.job && !player.analysisReady()) this.cancel();
    if (!context || this.job || typeof analyseMixReference==="undefined" || !this.valid(context) || !player.analysisReady() ||
        player.repeat==="one" || player.mixPreparation?.pending) return;
    const target=String(player.queue[player.index+1]?.id || "");
    const index=context.enrichment.indexOf(target);
    const appending=index<0;
    const song=appending ? context.reserve.shift() : context.enrichment.splice(index,1)[0];
    if (!song) return;
    const job={context,song,appending,controller:new AbortController()};
    this.job=job;
    this.enrich(job);
  }

  cancel() {
    const job=this.job;
    if (!job || job.controller.signal.aborted) return;
    job.controller.abort();
    if (this.context===job.context && !job.measured) {
      const queue=job.appending ? job.context.reserve : job.context.enrichment;
      if (!queue.includes(job.song)) queue.unshift(job.song);
    }
  }

  async enrich(job) {
    const {context,song,appending,controller}=job;
    const active=()=>!controller.signal.aborted && this.valid(context) && this.player.analysisReady();
    try {
      if (!await analyseMixReference(song,active,controller.signal) || !active()) return;
      if (!appending) {job.measured=true;return;}
      const player=this.player;
      const protectedIndex=Math.min(player.index+1,player.queue.length-1);
      const data=await App.api.post("/api/acoustic/mix",{song:context.reference,preset:context.preset,
        continuation:{candidate:song,existing:this.ids(),protected:protectedIndex,
          seconds:player.queue.reduce((sum,item)=>sum+(item.duration || 0),0)}});
      if (!active()) return;
      job.measured=true;
      if (!data.songs?.length) return;
      const index=data.insertAt;
      if (!Number.isInteger(index) || index<=player.index || index>player.queue.length ||
          (index<=player.index+1 && index<player.queue.length)) return;
      context.expected.splice(index,0,...data.songs.map(item=>String(item.id)));
      context.enrichment.push(...(data.enrichment || []));
      player.insertMixSongs(index,data.songs,data.transitions);
    } catch (_) { /* La lecture continue et les passages déjà enregistrés restent disponibles. */ }
    finally {if (this.job===job) this.job=null;}
  }
}
