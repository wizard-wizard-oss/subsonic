// Lecteur PC : répétition, mélange de la suite, coupure du son, cœur du titre en cours, et file d'attente
// (cœurs, sélection multiple, enregistrement en playlist). Usage : node tests/e2e_player_controls.js [jsdom]
const assert = require("node:assert/strict"), fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const {JSDOM} = require(process.argv[2] || "jsdom");
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
let failures = 0;
const check = (name, ok) => { console.log((ok ? "OK   " : "FAIL ") + name); if (!ok) failures++; };

function page(files) {
  const dom = new JSDOM('<div id="video"></div><footer id="player"></footer>',
                        {url: "https://music.example/", runScripts: "outside-only", pretendToBeVisual: true});
  const w = dom.window, run = code => vm.runInContext(code, dom.getInternalVMContext());
  const proto = w.HTMLMediaElement.prototype;
  Object.defineProperty(proto,"readyState",{configurable:true,get(){return 4;}});
  Object.defineProperty(proto,"buffered",{configurable:true,get(){return {length:1,start:()=>0,end:()=>this.duration || 300};}});
  proto.play = function () {
    Object.defineProperty(this, "paused", {value: false, configurable: true});
    w.plays = (w.plays || 0) + 1;
    this.dispatchEvent(new w.Event("play"));
    return Promise.resolve();
  };
  proto.pause = function () { Object.defineProperty(this, "paused", {value: true, configurable: true}); };
  proto.load = function () { this.currentTime = 0; };
  w.errors = [];
  w.addEventListener("error", e => w.errors.push(e.message));
  run("window.Views = {};");                       // playlists.js complète Views (pages de playlist), sans objet ici
  for (const file of files) run(fs.readFileSync(path.join(__dirname, "../src/web-pc/static/js/" + file + ".js"), "utf8"));
  run(`App.user = {id: 1, username: "bob", roles: ["stream", "playlist"]};
    window.posts = [];
    App.api.post = async (url, body) => { posts.push({url, body}); return url === "/api/playlist/create"
      ? {playlist: {id: "p9", name: body.name}} : {added: (body.songIds || body.items || []).length}; };
    App.api.get = async () => ({playlists: []});
    App.toast = () => {};
    App.player = new Player(new PlaybackEngine(new Audio(), document.getElementById("video")));`);
  return {w, run, dom};
}

const songs = 'window.songs = [1, 2, 3, 4, 5, 6].map(i => ({id: "s" + i, title: "Titre " + i, duration: 200}))';

function playerChecks() {
  const {run, dom} = page(["core", "engine", "player"]);
  run(songs + "; App.player.playList(songs, 0)");
  check("répétition : désactivée au départ", run("App.player.repeat") === "off");
  run("App.player.cycleRepeat()");
  check("répétition : toute la file, puis le titre seul, puis désactivée",
        run("App.player.repeat") === "all" && run('App.local.get("repeat")') === "all" &&
        run("App.player.cycleRepeat(), App.player.repeat") === "one" && run("App.player.cycleRepeat(), App.player.repeat") === "off");
  run("App.player.load(5); App.player.audio.dispatchEvent(new Event('ended'))");
  check("sans répétition : la file s'arrête au dernier titre", run("App.player.index") === 5);
  run('App.player.repeat = "all"; App.player.audio.dispatchEvent(new Event("ended"))');
  check("répéter la file : après le dernier titre, on repart du premier", run("App.player.index") === 0);
  run("App.player.load(5); App.player.next()");
  check("répéter la file : « suivant » sur le dernier titre revient au premier", run("App.player.index") === 0);
  run('App.player.load(2); App.player.repeat = "one"; window.plays = 0; App.player.audio.dispatchEvent(new Event("ended"))');
  check("répéter le titre : le même titre recommence", run("App.player.index") === 2 && run("window.plays") === 1);
  run("App.player.next()");
  check("répéter le titre : « suivant » passe quand même au titre d'après", run("App.player.index") === 3);

  run('App.player.repeat = "off"; App.player.playList(songs, 2); window.before = App.player.queue.slice(); App.player.history = [];' +
      'Math.random = (() => { let n = 0; return () => [0.1, 0.9, 0.4][n++ % 3]; })(); App.player.shuffleUpcoming()');
  check("mélanger : le titre en cours et ceux déjà passés ne bougent pas",
        run("App.player.index === 2 && App.player.current === before[2] && App.player.queue[0] === before[0] && App.player.queue[1] === before[1]"));
  check("mélanger : la suite change d'ordre sans perdre de titre",
        run("App.player.queue.slice(3).map(s => s.id).join() !== before.slice(3).map(s => s.id).join()") &&
        run("App.player.queue.slice(3).map(s => s.id).sort().join() === before.slice(3).map(s => s.id).sort().join()"));
  run("App.player.undo()");
  check("mélanger : « Annuler » rend l'ordre d'avant", run("App.player.queue.map(s => s.id).join() === before.map(s => s.id).join()"));

  run("App.player.setVolume(0.5); App.player.toggleMute()");
  check("couper le son : volume à zéro", run("App.player.audio.volume") === 0 && run("App.player.muted"));
  run("App.player.toggleMute()");
  check("remettre le son : le volume d'avant revient", run("App.player.audio.volume") === 0.5 && !run("App.player.muted"));

  run("App.player.playList(songs, 1); App.player.history = []; App.player.removeIndexes([0, 1, 3])");
  check("retirer une sélection : le titre en cours reste, les autres partent",
        run("App.player.queue.map(s => s.id).join()") === "s2,s3,s5,s6" && run("App.player.current.id") === "s2");
  run("App.player.undo()");
  check("retirer une sélection : un seul « Annuler » remet tout", run("App.player.queue.length") === 6 && run("App.player.current.id") === "s2");
  run('App.player.playList(songs,0);window.pending=App.player.requestPlayback();App.player.ended()');
  check("une fin automatique laisse le mix en préparation valide",run('pending()'));
  run('App.player.next()');
  check("Suivant annule les anciennes préparations",!run('pending()'));
  run('window.pending=App.player.requestPlayback();App.player.playAt(2)');
  check("choisir un titre de la file annule les anciennes préparations",!run('pending()') && run('App.player.index')===2);
  dom.window.close();
}

async function crossfadeChecks() {
  const {w,run,dom} = page(["core","engine","player-crossfade","player"]);
  run(songs + '; App.player.playList(songs.slice(0,2),0,false,' +
      '[{source:"s1",target:"s2",seconds:4,start:196,offset:.2,rate:1.04,aligned:true,rateRampSeconds:8}]);');
  run('window.outgoing=App.player.audio.audio; outgoing.dispatchEvent(new Event("loadedmetadata")); ' +
      'Object.defineProperty(outgoing,"duration",{value:200,configurable:true}); ' +
      'outgoing.currentTime=196; outgoing.dispatchEvent(new Event("timeupdate"));');
  await wait(20);
  check("fondu : second flux démarré sans changer le titre courant",
        run('App.player.current.id==="s1" && App.player.mixFade && App.player.mixFade.incoming && !App.player.mixFade.incoming.paused'));
  if (run('!!(App.player.mixFade && App.player.mixFade.incoming)')) {
    run('window.incoming=App.player.mixFade.incoming; outgoing.currentTime=198; ' +
        'outgoing.dispatchEvent(new Event("timeupdate"));');
    check("fondu : les deux flux ont un volume intermédiaire", run("outgoing.volume>0 && outgoing.volume<0.8 && incoming.volume>0 && incoming.volume<0.8"));
    run('outgoing.currentTime=200; outgoing.dispatchEvent(new Event("timeupdate"));');
    check("fondu : la lecture continue sur le nouveau flux sans rechargement",
          run('App.player.index===1 && App.player.audio.audio===incoming && incoming.volume===0.8 && outgoing.paused'));
    check("fondu : le tempo reste ajusté au moment du passage",run("incoming.playbackRate===1.04"));
    run('incoming.currentTime+=4; incoming.dispatchEvent(new Event("timeupdate"));');
    check("fondu : retour progressif au tempo naturel",run("Math.abs(incoming.playbackRate-1.02)<.005"));
    run('incoming.currentTime+=4; incoming.dispatchEvent(new Event("timeupdate"));');
    check("fondu : tempo naturel retrouvé",run("incoming.playbackRate===1"));
    run('App.player.playList(songs.slice(0,2),0,false,[{source:"s1",target:"s2",seconds:4,start:196}]); ' +
        'window.second=App.player.audio.audio; second.dispatchEvent(new Event("loadedmetadata")); ' +
        'Object.defineProperty(second,"duration",{value:200,configurable:true}); second.currentTime=196; second.dispatchEvent(new Event("timeupdate"));');
    await wait(20);
    run('App.player.next()');
    check("fondu : Suivant annule la lecture chevauchée", run('App.player.index===1 && !App.player.mixFade'));
    run('App.player.playList(songs.slice(0,2),0,false,[{source:"s1",target:"s2",seconds:4,start:196}]); ' +
        'window.third=App.player.audio.audio; third.dispatchEvent(new Event("loadedmetadata")); ' +
        'Object.defineProperty(third,"duration",{value:200,configurable:true}); third.currentTime=196; third.dispatchEvent(new Event("timeupdate"));');
    await wait(20);
    run('App.player.mixFade.incoming.dispatchEvent(new Event("error")); third.dispatchEvent(new Event("timeupdate"))');
    check("fondu : erreur du flux entrant, volume restauré et lecture normale",
          run("!App.player.mixFade && third.volume===0.8 && App.player.current.id==='s1'"));
    run('third.dispatchEvent(new Event("ended"))');
    check("fondu : le titre suivant reste lisible normalement",run("App.player.current.id==='s2'"));
    run('App.player.playList(songs.slice(0,2),0,false,[{source:"s1",target:"s2",seconds:4,start:196,sourceDuration:200,offset:20}]); ' +
        'window.shorter=App.player.audio.audio; shorter.dispatchEvent(new Event("loadedmetadata")); ' +
        'Object.defineProperty(shorter,"duration",{value:194,configurable:true}); shorter.currentTime=190; shorter.dispatchEvent(new Event("timeupdate"));');
    await wait(20);
    check("fondu : utilise la durée réelle du flux et conserve le point d'entrée",
          run("App.player.mixFade && App.player.mixFade.incoming.currentTime>=20 && !App.player.mixFade.incoming.paused"));
    run('App.player.playList(songs.slice(0,2),0,false,[{source:"s1",target:"s2",seconds:0,start:200,sourceDuration:200}]); '+
        'window.soft=App.player.audio.audio; soft.dispatchEvent(new Event("loadedmetadata")); '+
        'Object.defineProperty(soft,"duration",{value:200,configurable:true});soft.currentTime=198;soft.dispatchEvent(new Event("timeupdate"));');
    await wait(20);
    check("fondu : même une ancienne transition incompatible obtient un fondu de secours",run("App.player.mixFade && App.player.mixFade.plan.seconds>0"));
    run('App.player.playList(songs.slice(0,2),0,false,[{source:"s1",target:"s2",seconds:4,start:196}]); '+
        'window.manual=App.player.audio.audio; manual.dispatchEvent(new Event("loadedmetadata")); '+
        'Object.defineProperty(manual,"duration",{value:200,configurable:true});manual.currentTime=25;App.player.next();');
    await wait(20);
    check("fondu : Suivant anticipe le passage avec un fondu court",run("App.player.index===0 && App.player.mixFade && App.player.mixFade.started"));
    run('manual.currentTime=29;manual.dispatchEvent(new Event("timeupdate"));');
    check("fondu : Suivant arrive bien sur le titre demandé",run("App.player.index===1 && !App.player.mixFade"));
    run('App.player.playList(songs.slice(0,2),0,false,[{source:"s1",target:"s2",seconds:4,start:196}]); '+
        'window.bufferedSource=App.player.audio.audio; bufferedSource.dispatchEvent(new Event("loadedmetadata")); '+
        'Object.defineProperty(bufferedSource,"duration",{value:200,configurable:true});bufferedSource.currentTime=190;bufferedSource.dispatchEvent(new Event("timeupdate")); '+
        'window.bufferedTarget=App.player.mixFade.incoming;Object.defineProperty(bufferedTarget,"readyState",{value:1,configurable:true});'+
        'bufferedSource.currentTime=197;bufferedSource.dispatchEvent(new Event("timeupdate"));');
    await wait(20);
    check("fondu : le flux sortant reste audible tant que le suivant n'est pas prêt",run("bufferedSource.volume===0.8 && !App.player.mixFade.started"));
    run('Object.defineProperty(bufferedTarget,"readyState",{value:4,configurable:true});bufferedSource.currentTime=198;bufferedSource.dispatchEvent(new Event("timeupdate"))');
    await wait(20);
    check("fondu : reprise dès que le flux suivant est effectivement prêt",run("App.player.mixFade && App.player.mixFade.started"));
  }
  dom.window.close();
}

async function browserPreparationChecks() {
  const {w,run,dom}=page(["core","engine","player-crossfade","player"]);
  const pending=[];
  w.Worker=class {
    postMessage(data) {
      pending.push(data);
      setTimeout(()=>this.onmessage?.({data:{status:"aligned",textureCompatible:true,transition:{source:data.source.song,target:data.target.song,
        seconds:4,start:196,offset:12,rate:1.02,aligned:true,sourceDuration:200}}}),0);
    }
    terminate() {}
  };
  const prepPath=path.join(__dirname,"../src/web-pc/static/js/player-mix-preparation.js");
  if (!fs.existsSync(prepPath)) {check("fondu : module de préparation dans le navigateur",false);dom.window.close();return;}
  run(fs.readFileSync(prepPath,"utf8"));
  run('App.player=new Player(new PlaybackEngine(new Audio(), document.getElementById("video"))); '+songs+`;
    window.prepRequests=[]; App.api.post=async(path,body)=>{prepRequests.push({path,body}); return {status:"ready",source:{song:body.source},target:{song:body.target},policy:{}};};
    App.player.playList(songs.slice(0,3),0,false,[{source:"s1",target:"s2",seconds:4,start:196},{source:"s2",target:"s3",seconds:4,start:196}]);
    window.probed=App.player.audio.audio; probed.dispatchEvent(new Event("loadedmetadata"));
    Object.defineProperty(probed,"duration",{value:200,configurable:true}); probed.currentTime=20; probed.dispatchEvent(new Event("timeupdate"));`);
  await wait(20);
  check("fondu : le navigateur reçoit les deux extraits avant les dernières secondes",
        run("prepRequests[0]?.body.client===true && App.player.mixTransitions[0].aligned && App.player.mixTransitions[0].offset===12"));
  run('probed.currentTime=22;probed.dispatchEvent(new Event("timeupdate"))');await wait(20);
  check("fondu : préparation anticipée de la paire suivante, côté navigateur",
        pending.length===2 && run("prepRequests[1]?.body.source==='s2' && App.player.mixTransitions[1].aligned"));
  run('probed.currentTime=24;probed.dispatchEvent(new Event("timeupdate"))');await wait(20);
  check("fondu : aucune nouvelle préparation une fois les deux paires traitées",pending.length===2);
  run(`window.prepRequests=[]; App.api.post=async(path,body)=>{prepRequests.push({path,body});return {status:"ready",source:{song:body.source},target:{song:body.target},policy:{},extended:body.extended};};`);
  w.Worker=class {
    postMessage(data) {
      setTimeout(()=>this.onmessage?.({data:data.target.song==='s2' ? {status:data.extended?'incompatible':'uncertain'} :
        {status:"aligned",textureCompatible:true,transition:{source:data.source.song,target:data.target.song,seconds:4,start:196,offset:12,rate:1.02,aligned:true,sourceDuration:200}}}),0);
    }
    terminate() {}
  };
  run(`App.player.playList(songs.slice(0,3),0,false,[{source:"s1",target:"s2",seconds:4,start:196},{source:"s2",target:"s3",seconds:4,start:196}]);
    window.probed=App.player.audio.audio; probed.dispatchEvent(new Event("loadedmetadata"));
    Object.defineProperty(probed,"duration",{value:200,configurable:true});probed.currentTime=20;probed.dispatchEvent(new Event("timeupdate"));`);
  await wait(40);
  check("fondu : analyse étendue uniquement si le premier examen est incertain",run("prepRequests[0].body.extended===false && prepRequests[1].body.extended===true"));
  check("fondu : morceau écarté uniquement après confirmation d'une autre transition calée",run(`App.player.queue.map(s=>s.id).join()==='s1,s3' &&
    prepRequests[2].body.target==='s3' && App.player.mixTransitions.some(p=>p.source==='s1' && p.target==='s3' && p.aligned)`));
  run('App.player.undo()');
  check("fondu : annulation du retrait automatique",run("App.player.queue.map(s=>s.id).join()==='s1,s2,s3'"));
  dom.window.close();
}

async function mixGrowthChecks() {
  const {w,run,dom}=page(["core","engine","player-mix-growth","player"]);
  const examined=[];
  w.analyseMixReference=async(id,active)=>{examined.push(id);return active();};
  run(songs+`; window.extensionCalls=[]; App.api.post=async(path,body)=>{extensionCalls.push(body);return {
      songs:[songs[3]],insertAt:2,transitions:[{source:"s2",target:"s4",start:196,seconds:4},{source:"s4",target:"s3",start:196,seconds:4}]};};
    App.player.playList(songs.slice(0,3),0,false,[],{reference:"s1",preset:"ascending_energy",enrichment:["s2"],reserve:["s4"]});
    window.growing=App.player.audio.audio; growing.dispatchEvent(new Event('loadedmetadata'));growing.currentTime=20;growing.dispatchEvent(new Event('timeupdate'));`);
  await wait(20);
  check("mix évolutif : le prochain titre incomplet est enrichi avant la réserve",examined.join()==="s2");
  run('growing.currentTime=21;growing.dispatchEvent(new Event("timeupdate"))');await wait(20);
  check("mix évolutif : la signature enrichie rejoint le mix selon sa position mesurée",examined.join()==="s2,s4" &&
    run("App.player.queue.map(s=>s.id).join()==='s1,s2,s4,s3' && extensionCalls[0].continuation.protected===1 && App.player.current.id==='s1'"));
  run('App.player.undo()');
  check("mix évolutif : insertion annulable sans changer la lecture",run("App.player.queue.map(s=>s.id).join()==='s1,s2,s3'"));
  run(`App.player.playList(songs.slice(0,3),0,false,[],{reference:"s1",preset:"ascending_energy",enrichment:["s2"],reserve:[]});
    window.growing=App.player.audio.audio;growing.dispatchEvent(new Event('loadedmetadata'));Object.defineProperty(growing,"readyState",{value:1,configurable:true});growing.currentTime=20;growing.dispatchEvent(new Event('timeupdate'));`);
  await wait(20);
  check("mix évolutif : aucune analyse si le flux audio attend ses données",examined.length===2);
  dom.window.close();
}

function transitionMathChecks() {
  const ctx=vm.createContext({atob:encoded=>Buffer.from(encoded,'base64').toString('latin1')});
  for (const file of ['descriptors.js','transition-maths.js'])
    vm.runInContext(fs.readFileSync(path.join(__dirname,'../src/web-pc/static/acoustic',file),'utf8'),ctx);
  const prepare=vm.runInContext('TransitionMath.prepare',ctx);
  const policy={sampleRate:8000,envelopeRate:50,windowSeconds:12,minimumBpm:75,maximumBpm:175,pulseConfidence:.4,
    percussiveGate:.4,attackScale:3,maxBpmDelta:.06,fadeSeconds:4,rateRampSeconds:8,cueSkipWeight:.08,minimumSimilarity:.84,cueGuideImprovement:.15,softFadeSeconds:2.5};
  function clip(song,position,length,tempo) {
    const raw=Buffer.alloc(length*policy.sampleRate*2);
    for (let i=0;i<raw.length/2;i++) {
      const time=i/policy.sampleRate,bpm=typeof tempo==='function'?tempo(time):tempo;
      const power=.1+.8*Math.max(0,Math.cos(2*Math.PI*bpm*time/60))**8;
      raw.writeInt16LE(Math.round(20000*Math.sin(2*Math.PI*400*time)*power),i*2);
    }
    return {song,position,duration:200,pcm:raw.toString('base64'),signature:[255,0]};
  }
  const source=clip('a',188,12,120),target=clip('b',0,12,120);
  const aligned=prepare({source,target,policy});
  check("calcul local : les pulsations compatibles sont calées",aligned.status==='aligned' && aligned.transition.aligned &&
    Math.abs(aligned.transition.rate-1)<.02 && aligned.textureCompatible);
  check("calcul local : les deux pulsations incompatibles sont détectées",prepare({source,target:clip('b',0,12,150),policy}).status==='incompatible');
  const extended=prepare({source,target:clip('b',0,30,time=>time<12?150:120),policy});
  check("calcul local : analyse étendue et point d'entrée après l'intro",extended.status==='aligned' && extended.transition.offset>=12);
  const guide=(position,vector)=>({position,vector,mel:vector,energy:.5,periodicity:.8});
  const guided=prepare({source,target:clip('b',0,12,150),policy,reference:guide(188,[1,0]),
    entries:[guide(0,[0,1]),guide(30,[.1,1]),guide(60,[1,0])]});
  check("calcul local : le troisième passage déjà analysé peut guider la seconde tentative",guided.suggestedOffset===60);
  const similarBeat=prepare({source,target,policy,reference:guide(188,[1,0]),entries:[guide(0,[0,1]),guide(60,[1,0])]});
  check("calcul local : une texture plus proche l'emporte sur un simple accord de tempo",similarBeat.status==='uncertain' && similarBeat.suggestedOffset===60);
}

async function interfaceChecks() {
  const {w, run, dom} = page(["core", "icons", "song-columns", "engine", "player-crossfade", "player", "player-bar", "queue-selection", "queue", "song-heart", "playlists", "acoustic-mix"]);
  const $ = s => w.document.querySelector(s), $$ = s => [...w.document.querySelectorAll(s)];
  run(`App.songColumns = ["track", "artist", "duration"]; App.preferences = {};
    App.texts = {"player.remove_selected": "Retirer ({count})", "player.saved_name": "File du {date}", "acoustic.same_mood": "Même ambiance"};
    window.ExtMusic = {favorites: new Set()};
    window.Dialogs = {newPlaylist: async name => { window.suggested = name; return {name: "Ma file", community: false}; },
                      open() {}, close() {}};
    App.lyrics = {toggle() {}};
    App.queuePanel = new QueuePanel(App.player);
    App.playerBar = new PlayerBar(document.getElementById("player"), App.player);
    ${songs}; songs[4] = {id: "yt1", ext: "youtube", youtubeId: "yt1", title: "Vidéo", duration: 100};
    App.player.playList(songs, 0); App.queuePanel.open();`);
  check("lecteur : cœur, répétition, mélange et coupure du son présents",
        !!$(".player-favorite") && !!$(".player-repeat") && !!$(".player-shuffle") && !!$(".player-mute"));

  const busy = () => $(".player-buttons .play").getAttribute("aria-busy") === "true";
  const status = () => $(".player-loading-status")?.textContent;
  run(`window.loadingAudio=App.player.audio.audio;
    Object.defineProperty(loadingAudio,"readyState",{value:1,configurable:true});App.player.next()`);
  check("lecteur : chargement affiché durant le passage au titre suivant",busy() && status()==="player.loading_track");
  run('Object.defineProperty(loadingAudio,"readyState",{value:4,configurable:true});loadingAudio.dispatchEvent(new Event("playing"))');
  check("lecteur : indicateur retiré dès que le flux est prêt",!busy() && status()==="");
  run('loadingAudio.dispatchEvent(new Event("waiting"))');
  check("lecteur : mise en mémoire tampon signalée",busy());
  run('loadingAudio.dispatchEvent(new Event("error"))');
  check("lecteur : indicateur retiré sur erreur",!busy());
  run(`App.player.playList(songs.slice(0,2),0,false,[{source:"s1",target:"s2",start:196,seconds:4}]);
    loadingAudio=App.player.audio.audio;loadingAudio.dispatchEvent(new Event("loadedmetadata"));
    loadingAudio.currentTime=20;App.player.next()`);
  check("lecteur : le prochain titre est annoncé pendant la préparation du fondu",busy() && status()==="player.loading_next");
  await wait(20);
  check("lecteur : le fondu prêt efface l'indicateur",!busy());
  run('App.player.playList(songs,0)');

  check("lecteur : lien même ambiance visible", !!$(".player-acoustic-mix") && !$(".player-acoustic-mix").hidden && $(".player-acoustic-mix").textContent.includes("Même ambiance"));
  check("lecteur : accès aux autres profils sans quitter le titre", !!$(".player-mix-options") && !$(".player-mix-options").hidden);
  if ($(".player-acoustic-mix")) {
    run(`window.normalPost=App.api.post; App.api.post=async (url,body)=>{if(url==="/api/acoustic/mix") {posts.push({url,body});return {songs:[{id:"similar",title:"Proche"}]};} return normalPost(url,body);}`);
    $(".player-acoustic-mix").click(); await wait(20);
    check("même ambiance : mix du morceau courant", run("posts.some(p=>p.url==='/api/acoustic/mix' && p.body.song==='s1') && App.player.current.id==='similar'"));
    run('App.api.post=normalPost; App.player.playList(songs,4)');
    check("pas de mix acoustique pour un morceau extérieur", $(".player-acoustic-mix").hidden);
    run('App.player.playList(songs,0)');
  }

  $(".player-favorite").click();
  await wait(20);
  check("cœur du lecteur : le titre en cours passe en favori",
        run("posts.some(p => p.url === '/api/favorite' && p.body.kind === 'song' && p.body.id === 's1' && p.body.on)") &&
        $(".player-favorite").classList.contains("on"));
  check("cœur du lecteur : la ligne de la file suit", $$(".queue-row")[0].querySelector(".heart").classList.contains("on"));
  $$(".queue-row")[1].querySelector(".heart").click();
  await wait(20);
  check("cœur d'une ligne de la file : favori du titre", run("songs[1].starred === true"));

  $(".player-repeat").click();
  check("bouton répétition : l'état est montré", $(".player-repeat").dataset.mode === "all" &&
        $(".player-repeat").getAttribute("aria-pressed") === "true");
  $(".player-mute").click();
  check("bouton haut-parleur : coupe le son", run("App.player.audio.volume") === 0 && $(".volume").value === "0");
  $(".player-mute").click();

  const boxes = () => $$(".queue-row .queue-select");
  check("file : une case par ligne", boxes().length === 6);
  check("file : actions de sélection inactives sans sélection",
        $(".queue-remove-selected").disabled && $(".queue-add-selected").disabled);
  boxes()[1].dispatchEvent(new w.MouseEvent("click", {bubbles: true}));
  boxes()[3].dispatchEvent(new w.MouseEvent("click", {bubbles: true, shiftKey: true}));
  check("file : Maj + clic coche toute la plage", boxes().map(b => b.checked).join() === "false,true,true,true,false,false");
  check("file : le nombre de titres choisis est affiché", $(".queue-remove-selected").textContent.includes("3"));
  $(".queue-remove-selected").click();
  check("file : retirer la sélection", run("App.player.queue.map(s => s.id).join()") === "s1,yt1,s6");
  check("file : plus rien de coché après le retrait", boxes().every(b => !b.checked));
  run("App.player.undo()");
  $(".queue-select-all").click();
  check("file : tout cocher", boxes().every(b => b.checked));
  $(".queue-select-all").click();
  check("file : tout décocher", boxes().every(b => !b.checked));

  run("posts.length = 0");
  $(".queue-save").click();
  await wait(50);
  const create = run("JSON.stringify(posts.find(p => p.url === '/api/playlist/create'))");
  check("enregistrer la file : playlist créée avec les titres Subsonic dans l'ordre",
        !!create && JSON.parse(create).body.songIds.join() === "s1,s2,s3,s4,s6");
  check("enregistrer la file : les titres d'ailleurs suivent dans la même playlist",
        run("posts.some(p => p.url === '/api/playlist/add-ext' && p.body.id === 'p9' && p.body.items[0].id === 'yt1')"));
  check("enregistrer la file : un nom est proposé", !!run("window.suggested"));
  check("aucune erreur JavaScript", w.errors.length === 0);
  dom.window.close();
}

(async () => {
  try {
    playerChecks();
    transitionMathChecks();
    await crossfadeChecks();
    await browserPreparationChecks();
    await mixGrowthChecks();
    await interfaceChecks();
  } catch (error) {
    console.error(error);
    failures++;
  }
  console.log(failures ? "ÉCHECS : " + failures : "TOUT PASSE");
  process.exit(failures ? 1 : 0);
})();
