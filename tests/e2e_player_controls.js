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

async function interfaceChecks() {
  const {w, run, dom} = page(["core", "icons", "song-columns", "engine", "player", "player-bar", "queue-selection", "queue", "song-heart", "playlists"]);
  const $ = s => w.document.querySelector(s), $$ = s => [...w.document.querySelectorAll(s)];
  run(`App.songColumns = ["track", "artist", "duration"]; App.preferences = {};
    App.texts = {"player.remove_selected": "Retirer ({count})", "player.saved_name": "File du {date}"};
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
    await interfaceChecks();
  } catch (error) {
    console.error(error);
    failures++;
  }
  console.log(failures ? "ÉCHECS : " + failures : "TOUT PASSE");
  process.exit(failures ? 1 : 0);
})();
