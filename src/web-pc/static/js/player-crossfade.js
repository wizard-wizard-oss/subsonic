"use strict";
/* Un fondu entre deux flux Subsonic. Le moteur conserve le flux sortant jusqu'au passage effectif
   au suivant ; il abandonne le chevauchement si le second flux est refusé ou la file change. */
class PlayerCrossfade {
  constructor(player, source, target, plan, start, aligned, original=plan, manual=false) {
    this.player = player;
    this.source = source;
    this.target = target;
    this.plan = plan;
    this.original=original;
    this.manual=manual;
    this.deadline=Date.now()+PLAYER_TRANSITION_POLICY.manualWaitMs;
    this.soft=plan.style==="soft";
    this.start = start;
    this.outgoing = player.audio.audio;
    this.incoming = new Audio();
    this.incoming.preload = "auto";
    this.incoming.volume = 0;
    this.incoming.muted = true;
    this.incoming.playbackRate = aligned ? plan.rate || 1 : 1;
    if ("preservesPitch" in this.incoming) this.incoming.preservesPitch=true;
    this.incoming.addEventListener("loadedmetadata",()=>this.seekEntry(),{once:true});
    this.incoming.addEventListener("error", () => this.fail(), {once:true});
    this.incoming.src = player.streamUrl(target);
    if (this.incoming.readyState>=1) this.seekEntry();
    this.timer = setInterval(() => this.tick(), 40);
  }

  valid() {
    return this.player.mixFade === this && this.player.current === this.source &&
      this.player.queue[this.player.index+1] === this.target && (this.manual || this.player.repeat !== "one") &&
      this.player.audio.audio === this.outgoing;
  }

  seekEntry() {
    if (this.started || this.cancelled || this.seekPrepared) return;
    try {if (this.plan.offset) this.incoming.currentTime=this.plan.offset;this.seekPrepared=true;}
    catch (_) {this.fail();}
  }

  ready() {return this.seekPrepared && !this.incoming.seeking && this.incoming.readyState>=2;}
  get waiting() {return this.requested && (!this.started || !this.ready() || this.incoming.paused);}

  advanceManually() {
    this.manual=true;
    this.soft=true;
    this.start=this.outgoing.currentTime;
    this.plan={...this.plan,seconds:Math.min(this.plan.seconds,PLAYER_TRANSITION_POLICY.manualSeconds),rate:1,rateRampSeconds:0,aligned:false};
    this.incoming.playbackRate=1;
    this.deadline=Date.now()+PLAYER_TRANSITION_POLICY.manualWaitMs;
    this.tick();
  }

  tick() {
    if (!this.valid()) {this.cancel();return;}
    if (this.outgoing.paused) {if (this.manual) this.fail();else this.cancel();return;}
    const elapsed = this.outgoing.currentTime-this.start;
    if (elapsed < 0) return;
    if (this.manual && !this.started && Date.now()>this.deadline) {this.fail();return;}
    if (!this.manual && elapsed>=this.plan.seconds && !this.started) {this.fail();return;}
    if (!this.requested) {
      this.begin();
    }
    if (!this.started && this.playAccepted && this.ready()) this.startFade();
    if (!this.started) return;
    if (!this.ready() || this.incoming.paused) {
      this.outgoing.volume=this.player.audio.volume;
      this.incoming.volume=0;
      this.interrupted=true;
      if ((!this.manual && elapsed>=this.plan.seconds) || (this.manual && Date.now()>this.manualEnd)) this.fail();
      return;
    }
    if (this.interrupted) {this.setFadeStart();this.interrupted=false;}
    const time=this.outgoing.currentTime-this.fadeStart;
    const progress=this.manual ? Math.max(time,(Date.now()-this.wallStart)/1000)/this.fadeDuration : time/this.fadeDuration;
    if (progress>=1 || (!this.manual && elapsed>=this.plan.seconds)) {this.finish();return;}
    this.applyVolume(progress);
  }

  setFadeStart() {
    this.fadeStart=this.outgoing.currentTime;
    this.wallStart=Date.now();
    this.fadeDuration=this.manual ? this.plan.seconds : Math.max(.05,this.start+this.plan.seconds-this.fadeStart);
  }

  async begin() {
    this.requested = true;
    App.bus.emit("player",this.player);
    try {
      await this.incoming.play();
      if (!this.valid()) {this.incoming.pause();return;}
      if (!this.manual && this.outgoing.currentTime>=this.start+this.plan.seconds) {this.fail();return;}
      this.playAccepted=true;
      this.tick();
    } catch (error) {this.fail();}
  }

  startFade() {
    if (!this.manual && this.outgoing.currentTime-this.start>.25) this.soft=true;
    this.setFadeStart();
    this.manualEnd=Date.now()+this.plan.seconds*1000+PLAYER_TRANSITION_POLICY.manualWaitMs;
    this.started=true;
    this.incoming.muted=false;
    this.applyVolume(0);
    App.bus.emit("player",this.player);
  }

  applyVolume(ratio) {
    const angle = Math.max(0,Math.min(1,ratio))*Math.PI/2, level = this.player.audio.volume;
    this.outgoing.volume = level*Math.pow(Math.cos(angle),this.soft?2:1);
    this.incoming.volume = level*Math.pow(Math.sin(angle),this.soft?2:1);
  }

  finish() {
    if (!this.valid() || !this.started || this.incoming.paused || !this.ready()) return this.fail();
    clearInterval(this.timer);
    this.completed = true;
    this.player.completeMixFade(this);
    return true;
  }

  fail() {
    if (this.completed || this.cancelled) return false;
    const advance=this.manual && this.valid();
    this.player.failedMixFades.add(this.original);
    this.cancel();
    if (advance) this.player.load(this.player.index+1);
    return advance;
  }

  cancel() {
    if (this.completed || this.cancelled) return;
    this.cancelled = true;
    clearInterval(this.timer);
    this.incoming.pause();
    this.incoming.removeAttribute("src");
    this.incoming.load();
    if (this.player.audio.audio === this.outgoing) this.outgoing.volume = this.player.audio.volume;
    if (this.player.mixFade === this) {
      this.player.mixFade = null;
      App.bus.emit("player",this.player);
    }
  }
}
