"use strict";
/* Lecteur : file d'attente + moteur de lecture (engine.js : flux Subsonic relayé par le site, son Jamendo,
   lecteurs officiels YouTube et SoundCloud). Sa barre en bas de page est dans player-bar.js. */

const PLAYER_TRANSITION_POLICY={preloadSeconds:24,softSeconds:2.5,manualSeconds:2.5,manualWaitMs:1500,
  analysisLeadSeconds:32,minimumBufferSeconds:8,analysisStartSeconds:3};

class Player {
  constructor(engine) {
    this.audio = engine;
    this.queue = [];
    this.playbackRevision = 0;
    this.index = -1;
    this.resumePosition = null;
    this.mixFade = null;
    this.audioWaiting = false;
    this.loading = false;
    this.mixTransitions = [];
    this.failedMixFades = new Set();
    this.mixPreparation = typeof PlayerMixPreparation === "undefined" ? null : new PlayerMixPreparation(this);
    this.mixGrowth = typeof PlayerMixGrowth === "undefined" ? null : new PlayerMixGrowth(this);
    this.videoErrors = new Set();
    this.audio.volume = App.local.get("volume", 0.8);
    this.repeat = Player.REPEAT_MODES.includes(App.local.get("repeat")) ? App.local.get("repeat") : "off";
    this.audio.addEventListener("ended", () => this.ended());
    this.audio.addEventListener("error", () => {
      if (!this.current) return;
      if (this.audio.isYouTube) {
        this.reportVideoError((this.audio.error || {}).code);
        this.videoRefused(this.current);
      }
      else if (this.audio.isSoundCloud) this.soundRefused(this.current);
      else {this.loading=false;this.audioWaiting=false;App.bus.emit("player",this);App.toast(App.t("player.error") + " : " + this.current.title, "error");}
    });
    this.audio.addEventListener("autoplayblocked", () => this.reportVideoError("autoplay-blocked"));
    this.audio.addEventListener("play", () => {this.reportVideoPlayed();this.audioReady();});
    this.audio.addEventListener("timeupdate", () => {this.countListen();this.updateMixFade();});
    this.audio.addEventListener("pause", () => {if (!this.loading) this.audioWaiting=false;this.cancelMixFade();this.suspendAnalysis();});
    for (const kind of ["waiting","stalled","seeking"]) this.audio.addEventListener(kind,()=>{
      this.audioWaiting=true;this.suspendAnalysis();App.bus.emit("player",this);
    });
    for (const kind of ["playing","canplay","seeked"]) this.audio.addEventListener(kind,()=>this.audioReady());
    App.bus.on("queue", () => {if (this.mixFade && !this.mixFade.valid()) this.cancelMixFade();this.mixPreparation?.cancelIfObsolete();});
    for (const kind of ["play", "pause", "timeupdate", "durationchange", "volumechange"]) {
      this.audio.addEventListener(kind, () => App.bus.emit("player", this));
    }
  }

  get current() { return this.queue[this.index] || null; }
  get playing() { return !this.audio.paused && !!this.audio.src; }
  get position() { return this.resumePosition === null ? this.audio.currentTime : this.resumePosition; }
  get loadingStatus() {
    if (this.mixFade?.waiting) return "player.loading_next";
    if (this.current && !this.current.ext && (this.loading || (this.playing && this.audioWaiting))) return "player.loading_track";
    return "";
  }

  audioReady() {
    const audio=this.audio.audio;
    if (audio?.readyState>=3 && !audio.seeking) {this.audioWaiting=false;this.loading=false;}
    App.bus.emit("player",this);
  }

  analysisReady() {
    const audio=this.audio.audio,position=this.position,remaining=this.duration-position,policy=PLAYER_TRANSITION_POLICY;
    if (!audio || !this.playing || this.audioWaiting || this.mixFade || this.current?.ext || audio.seeking || audio.readyState<3 ||
        position<policy.analysisStartSeconds || remaining<policy.analysisLeadSeconds) return false;
    for (let i=0;i<audio.buffered.length;i++) {
      if (audio.buffered.start(i)<=position && audio.buffered.end(i)-position>=policy.minimumBufferSeconds) return true;
    }
    return false;
  }

  suspendAnalysis() {this.mixPreparation?.cancel();this.mixGrowth?.cancel();}

  /** Une préparation asynchrone ne peut démarrer qu'avant la prochaine demande de lecture. */
  requestPlayback() {
    const revision = ++this.playbackRevision;
    App.bus.emit("playback-request",this);
    return () => revision === this.playbackRevision;
  }

  /** Retrouver la liste sans charger de flux, lancer de lecture ou compter une écoute. */
  restoreQueue(songs, index, position, transitions) {
    this.cancelMixFade();
    this.mixTransitions = Player.validTransitions(transitions);
    this.failedMixFades = new Set();
    this.mixPreparation?.reset();
    this.mixGrowth?.reset();
    this.audioWaiting=false;
    this.loading=false;
    this.audio.stop();
    this.queue = songs.slice();
    this.index = songs.length ? index : -1;
    this.resumePosition = position;
    this.history = [];
    this.listen = null;
    this.reported = null;
    if (this.current) this.updateMediaSession(this.current);
    else if ("mediaSession" in navigator) navigator.mediaSession.metadata = null;
    App.bus.emit("queue", this);
    App.bus.emit("player", this);
  }

  playList(songs, start, shuffle, transitions, growth=null) {
    if (!songs.length) return;
    this.cancelMixFade();
    this.mixTransitions = shuffle ? [] : Player.validTransitions(transitions);
    this.failedMixFades = new Set();
    this.mixPreparation?.reset();
    this.requestPlayback();
    this.history = [];                                       // nouvelle file : rien à annuler
    this.queue = shuffle ? Player.shuffled(songs) : songs.slice();
    this.mixGrowth?.reset(shuffle ? null : growth);
    this.load(shuffle ? 0 : start || 0);
  }

  add(songs) {
    this.queue.push(...songs);
    if (this.index < 0) this.load(0);
    App.bus.emit("queue", this);
  }

  insertMixSongs(index,songs,transitions) {
    if (index<=this.index || index>this.queue.length || !songs.length) return;
    this.remember();
    this.queue.splice(index,0,...songs);
    for (const plan of Player.validTransitions(transitions)) {
      this.mixTransitions=this.mixTransitions.filter(item=>item.source!==plan.source || item.target!==plan.target);
      this.mixTransitions.push(plan);
    }
    App.bus.emit("queue",this);
  }

  playNext(songs) {
    if (this.index < 0) return this.add(songs);
    this.remember();
    this.queue.splice(this.index + 1, 0, ...songs);
    App.bus.emit("queue", this);
  }

  /** Choix explicite d'un titre de la file, distinct de l'avancement automatique. */
  playAt(index) {
    this.requestPlayback();
    this.load(index);
  }

  load(index, position = 0) {
    if (index < 0 || index >= this.queue.length) return;
    if (!this.queue[index].ext && !App.can("stream")) {          // droit Subsonic « écouter »
      App.toast(App.t("auth.missing_right"), "error");
      return;
    }
    this.cancelMixFade();
    this.suspendAnalysis();
    this.index = index;
    this.resumePosition = null;
    this.reported = null;
    this.videoErrors.clear();
    const song = this.current;
    this.audioWaiting=!song.ext;
    this.loading=!song.ext;
    this.startListen(song);
    const started = song.ext === "youtube" ? this.audio.playYouTube(song.youtubeId, position)
      : song.ext === "soundcloud" ? this.audio.playSoundCloud(song.soundcloudUrl, position)
      : this.audio.playUrl(song.ext === "jamendo" ? song.streamUrl : this.streamUrl(song), position);
    if (started && started.catch) started.catch(error => {
      if (this.current!==song || error?.name==="AbortError") return;
      this.loading=false;this.audioWaiting=false;App.bus.emit("player",this);
      if (error?.name==="NotAllowedError") App.toast(App.t("player.playback_blocked"),"error");
    });
    this.updateMediaSession(song);
    App.bus.emit("queue", this);
    App.bus.emit("player", this);
  }

  streamUrl(song) { return "/api/stream?" + new URLSearchParams({id:song.id}); }

  updateMixFade() {
    if (this.mixFade) {this.mixFade.tick();return;}
    if (this.prepareMixFade()) return;
    if (!this.analysisReady()) {this.suspendAnalysis();return;}
    this.mixPreparation?.update();
    this.mixGrowth?.update();
  }

  softMixPlan(plan) {
    const duration=plan.sourceDuration || plan.start+plan.seconds || this.duration;
    const seconds=Math.min(PLAYER_TRANSITION_POLICY.softSeconds,duration/3);
    return {...plan,start:duration-seconds,seconds,rate:1,aligned:false,rateRampSeconds:0,style:"soft",sourceDuration:duration};
  }

  prepareMixFade(manual=false) {
    const source = this.current, target = this.queue[this.index+1];
    if (!this.mixTransitions.length || !source || !target || source.ext || target.ext ||
        (!manual && this.repeat === "one") || this.audio.paused || (manual && this.audioWaiting) || !App.can("stream")) return false;
    const original = this.mixTransitions.find(item => item.source === String(source.id) && item.target === String(target.id));
    if (!original || this.failedMixFades.has(original)) return false;
    let plan=original.seconds>0 ? original : this.softMixPlan(original);
    const duration=this.audio.duration, expected=plan.sourceDuration || plan.start+plan.seconds;
    const known=Number.isFinite(duration) && duration>0;
    if (manual) plan={...plan,seconds:Math.min(PLAYER_TRANSITION_POLICY.manualSeconds,plan.seconds),aligned:false,rate:1,rateRampSeconds:0,style:"soft"};
    if (!(plan.seconds>0)) return false;
    const aligned=!manual && plan.aligned && (!known || Math.abs(duration-expected)<1);
    const start=manual ? this.position : aligned || !known ? plan.start : Math.max(0,duration-plan.seconds);
    if (!manual && (this.position<start-PLAYER_TRANSITION_POLICY.preloadSeconds || this.position>=start+plan.seconds)) return false;
    this.suspendAnalysis();
    this.mixFade = new PlayerCrossfade(this,source,target,plan,start,aligned,original,manual);
    this.mixFade.tick();
    return true;
  }

  cancelMixFade() {
    if (this.mixFade) this.mixFade.cancel();
  }

  completeMixFade(fade) {
    this.mixFade = null;
    this.index++;
    this.resumePosition = null;
    this.reported = null;
    this.videoErrors.clear();
    this.audio.adoptAudio(fade.incoming,fade.plan.rateRampSeconds || 0);
    this.audioWaiting=false;
    this.loading=false;
    this.startListen(this.current);
    if (this.listen) this.listen.last = this.audio.currentTime;
    this.updateMediaSession(this.current);
    App.bus.emit("queue",this);
    App.bus.emit("player",this);
  }

  /** Une seule remontée par code et tentative ; le diagnostic ne bloque jamais la lecture. */
  reportVideoError(code) {
    const song = this.current;
    if (!song || !this.audio.isYouTube || song.youtubeId !== this.audio.videoId) return;
    code = String(code || "unknown");
    if (this.videoErrors.has(code)) return;
    this.videoErrors.add(code);
    App.api.post("/api/ext/error", {id: song.youtubeId, code}).catch(() => {});
  }

  /** Écoute suivie par Subsonic (et Last.fm si la personne l'a relié) : « en cours » au démarrage, puis « écoutée » après
      la moitié du titre ou 4 minutes réellement écoutées (un saut en avant ne compte pas). Titres de Subsonic seulement. */
  startListen(song) {
    this.listen = null;
    if (song.ext || !App.can("stream")) return;
    this.listen = {song, heard: 0, last: 0, counted: false, requestId: App.requestId()};
    if (!App.can("scrobble")) return;
    App.api.post("/api/scrobble", {id: song.id, submission: false})
      .then(() => App.bus.emit("listening")).catch(() => { /* sans importance */ });
  }

  countListen() {
    const listen = this.listen;
    if (!listen || listen.counted) return;
    const time = this.audio.currentTime, step = time - listen.last;
    listen.last = time;
    if (step > 0 && step < 2) listen.heard += step;            // du temps écouté, pas un saut dans le titre
    const length = this.audio.duration, policy = App.listeningPolicy;
    if (!policy || (listen.heard < policy.maximum_seconds &&
        !(isFinite(length) && length >= policy.minimum_duration && listen.heard >= length * policy.fraction))) return;
    listen.counted = true;
    App.api.post("/api/listening/history", {id: listen.song.id, requestId: listen.requestId})
      .catch(() => { /* la lecture continue pendant une panne */ });
    if (App.can("scrobble")) {
      App.api.post("/api/scrobble", {id: listen.song.id, submission: true}).catch(() => { /* sans importance */ });
    }
  }

  /** Une vidéo YouTube a vraiment démarré : le site s'en souvient (elle passera en tête des résultats). */
  reportVideoPlayed() {
    const song = this.current;
    if (!song || song.ext !== "youtube" || this.reported === song) return;
    this.reported = song;
    App.api.post("/api/ext/played", {id: song.youtubeId}).catch(() => { /* sans importance */ });
  }

  /** Vidéo refusée par le lecteur intégré : une autre version du même titre si le serveur en trouve une sûre,
      sinon on propose de l'ouvrir sur youtube.com et on passe au titre suivant. Une seule autre version par titre :
      si elle est refusée aussi, on n'en cherche pas une troisième (sinon les refus s'enchaînent sans fin). */
  async videoRefused(song) {
    let other = null;
    if ((this.audio.error || {}).code !== "youtube-unreachable" && !song.replaces) {
      try {
        other = (await App.api.post("/api/ext/alternative", {id: song.youtubeId, title: song.title, artist: song.artist,
                                                             code: String((this.audio.error || {}).code || "")})).item;
      } catch (error) { /* rien de sûr : titre suivant */ }
    } else if (song.replaces) {                 // l'autre version refusée aussi : notée, sans en chercher une autre
      App.api.post("/api/ext/unplayable", {id: song.youtubeId, code: String((this.audio.error || {}).code || "")})
        .catch(() => { /* sans importance */ });
    }
    if (this.current !== song) return;
    if (other) {
      this.queue[this.index] = Object.assign({}, other, {coverId: other.imageUrl || "", replaces: song.youtubeId});
      App.toast(App.t("ext.other_version"));
      this.load(this.index);
      return;
    }
    App.toast(App.t("ext.refused") + " : " + song.title, "error", {label: App.t("ext.open_youtube"),
      run: () => window.open("https://www.youtube.com/watch?v=" + encodeURIComponent(song.youtubeId), "youtube",
                             "width=980,height=640")});
    this.next(false);
  }

  /** Titre refusé par le lecteur SoundCloud (privé, retiré, bloqué ici) : on propose sa page et on passe au suivant. */
  soundRefused(song) {
    App.toast(App.t("ext.refused_soundcloud") + " : " + song.title, "error", {label: App.t("ext.open_soundcloud"),
      run: () => window.open(song.pageUrl || "https://soundcloud.com", "soundcloud", "noopener")});
    this.next(false);
  }

  toggle() {
    if (!this.current) return;
    this.requestPlayback();
    if (this.resumePosition !== null) this.load(this.index, this.resumePosition);
    else if (this.audio.paused) this.audio.play();
    else {this.loading=false;this.audioWaiting=false;this.audio.pause();}
  }

  /** Titre suivant ; avec « répéter la file », le dernier titre est suivi du premier. */
  next(manual = true) {
    if (manual) this.requestPlayback();
    if (manual) {
      this.suspendAnalysis();
      if (this.mixFade && !this.audioWaiting && !this.mixFade.requested) {this.mixFade.advanceManually();return;}
      if (!this.mixFade && this.prepareMixFade(true)) return;
    }
    if (this.index + 1 < this.queue.length) this.load(this.index + 1);
    else if (this.repeat === "all" && this.queue.length) this.load(0);
  }

  /** Fin d'un titre : il recommence avec « répéter le titre », sinon on passe au suivant. */
  ended() {
    if (this.mixFade && this.mixFade.finish()) return;
    if (this.repeat === "one" && this.current) this.load(this.index);
    else this.next(false);
  }

  /** Bouton répétition : désactivée → toute la file → le titre seul → désactivée. */
  cycleRepeat() {
    const modes = Player.REPEAT_MODES;
    this.repeat = modes[(modes.indexOf(this.repeat) + 1) % modes.length];
    if (this.repeat === "one") {this.cancelMixFade();this.mixPreparation?.cancel();}
    App.local.set("repeat", this.repeat);
    App.bus.emit("player", this);
  }

  /** Mélange les titres à venir ; le titre en cours et ceux déjà passés restent à leur place (« Annuler » possible). */
  shuffleUpcoming() {
    const start = this.index + 1;
    if (this.queue.length - start < 2) return;
    this.remember();
    this.queue = this.queue.slice(0, start).concat(Player.shuffled(this.queue.slice(start)));
    App.bus.emit("queue", this);
  }

  previous() {
    this.requestPlayback();
    if (this.position > 4 || this.index === 0) this.seekTo(0);
    else this.load(this.index - 1);
  }

  get duration() {
    return isFinite(this.audio.duration) && this.audio.duration > 0 ? this.audio.duration : (this.current && this.current.duration) || 0;
  }

  seekTo(seconds) {
    if (!this.current || !this.duration) return;
    this.cancelMixFade();
    const position = Math.max(0, Math.min(this.duration, seconds));
    if (this.resumePosition !== null) this.resumePosition = position;
    else this.audio.currentTime = position;
    App.bus.emit("player", this);
    App.bus.emit("queue", this);
  }

  seekBy(seconds) { this.seekTo(this.position + seconds); }

  seekRatio(ratio) { this.seekTo(this.duration * ratio); }

  setVolume(value) {
    this.audio.volume = Math.max(0, Math.min(1, value));
    if (this.mixFade) this.mixFade.tick();
    App.local.set("volume", this.audio.volume);
  }

  get muted() { return this.audio.volume === 0; }

  /** Haut-parleur : coupe le son, puis rend le volume d'avant (ou un volume moyen s'il était déjà à zéro). */
  toggleMute() {
    if (this.muted) return this.setVolume(this.volumeBeforeMute || 0.8);
    this.volumeBeforeMute = this.audio.volume;
    this.setVolume(0);
  }

  removeAt(index) {
    if (index === this.index || index < 0 || index >= this.queue.length) return;
    this.remember();
    this.queue.splice(index, 1);
    if (index < this.index) this.index--;
    App.bus.emit("queue", this);
  }

  /** Retire plusieurs titres d'un coup (rangs cochés dans la file), sauf celui en cours ; un seul « Annuler » les remet. */
  removeIndexes(indexes) {
    const removed = new Set(indexes.filter(i => i !== this.index && i >= 0 && i < this.queue.length));
    if (!removed.size) return;
    this.remember();
    const before = [...removed].filter(i => i < this.index).length;   // un même titre peut être deux fois dans la file
    this.queue = this.queue.filter((song, i) => !removed.has(i));
    if (this.index >= 0) this.index -= before;
    App.bus.emit("queue", this);
  }

  clearUpcoming() {
    if (this.index + 1 >= this.queue.length) return;
    this.remember();
    this.queue = this.queue.slice(0, this.index + 1);
    App.bus.emit("queue", this);
  }

  /** Déplace un titre de la file (glisser-déposer) : il se retrouve à la place `to` ; la lecture continue. */
  move(from, to) {
    const last = this.queue.length - 1;
    if (from === to || from < 0 || from > last || to < 0 || to > last) return;
    this.remember();
    const [song] = this.queue.splice(from, 1);
    this.queue.splice(to, 0, song);
    if (from === this.index) this.index = to;
    else if (from < this.index && to >= this.index) this.index--;
    else if (from > this.index && to <= this.index) this.index++;
    App.bus.emit("queue", this);
  }

  /** « Annuler » : la file d'avant la dernière modification (retrait, vidage, déplacement). */
  remember() {
    this.history = (this.history || []).slice(-19);
    this.history.push({queue: this.queue.slice(), current: this.current});
  }

  get canUndo() { return !!(this.history && this.history.length); }

  undo() {
    if (!this.canUndo) return;
    const before = this.history.pop();
    const current = this.current;
    this.queue = before.queue;
    const kept = this.queue.indexOf(current);              // le titre en cours continue, où qu'il soit
    this.index = kept >= 0 ? kept : Math.min(this.index, this.queue.length - 1);
    App.bus.emit("queue", this);
  }

  updateMediaSession(song) {
    if (!("mediaSession" in navigator) || typeof MediaMetadata === "undefined") return;
    navigator.mediaSession.metadata = new MediaMetadata({
      title: song.title, artist: song.artist, album: song.album,
      artwork: song.coverId ? [{src: App.coverUrl(song.coverId, 300), sizes: "300x300"}] : []});
    navigator.mediaSession.setActionHandler("nexttrack", () => this.next());
    navigator.mediaSession.setActionHandler("previoustrack", () => this.previous());
  }

  static get REPEAT_MODES() { return ["off", "all", "one"]; }

  static validTransitions(transitions) {
    if (!Array.isArray(transitions)) return [];
    return transitions.filter(plan=>plan && typeof plan.source==="string" && typeof plan.target==="string" &&
      Number.isFinite(plan.start) && plan.start>=0 && Number.isFinite(plan.seconds) && plan.seconds>=0 &&
      (plan.offset===undefined || Number.isFinite(plan.offset) && plan.offset>=0) &&
      (plan.rate===undefined || Number.isFinite(plan.rate) && plan.rate>0) &&
      (plan.rateRampSeconds===undefined || Number.isFinite(plan.rateRampSeconds) && plan.rateRampSeconds>=0));
  }

  static shuffled(list) {
    const copy = list.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }
}
