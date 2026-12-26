// Paroles PC : agrandissement, clavier, lecture conservée et retour au panneau sans rechargement.
// Usage : node tests/e2e_lyrics.js [jsdom]
const assert = require("node:assert/strict"), fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const {test} = require("node:test");
const {JSDOM} = require(process.argv[2] || "jsdom");
const wait = () => new Promise(resolve => setTimeout(resolve, 40));

function page(t, response = {synced: "[00:00]Première ligne\n[00:05]Deuxième ligne", src: "LRCLIB"}) {
  const dom = new JSDOM(`<div id="app"><header class="topbar"></header><aside class="sidebar"></aside>
    <main id="main"><input value="Filtre conservé"><details open><summary>Section ouverte</summary></details></main>
    <aside class="chat-panel"></aside><aside class="lyrics-panel" id="lyrics-panel"></aside>
    <div class="video-window"><iframe></iframe></div><footer id="player"><button class="lyrics-toggle">Paroles</button></footer></div>`,
    {url: "https://music.example/", runScripts: "outside-only", pretendToBeVisual: true});
  const w = dom.window, d = w.document;
  const run = code => vm.runInContext(code, dom.getInternalVMContext());
  t.after(() => w.close());
  for (const file of ["core", "icons", "lyrics", "app"]) {
    run(fs.readFileSync(path.join(__dirname, "../src/web-pc/static/js/" + file + ".js"), "utf8"));
  }
  w.response = response;
  run(`App.music.boot = () => {}; window.requests = [];
    App.texts = {"lyrics.estimated":" · Synchronisation estimée", "lyrics.title":"Paroles", "lyrics.close":"Fermer les paroles (L)",
      "lyrics.expand":"Agrandir", "lyrics.reduce":"Réduire", "lyrics.reduce_hint":"Échap pour réduire",
      "lyrics.not_synced":" · non synchronisées, défilement estimé", "lyrics.source":"Source : {source}"};
    App.api.get = async url => { requests.push(url); return url === "/api/lyrics" ? window.response
      : {facts:[{k:"Artiste",t:"Anecdote conservée"}]}; };
    App.player = {audio:new Audio(), current:{id:"s1",title:"Titre",artist:"Artiste"},
      toggle(){window.toggled = true;}};
    App.player.audio.currentTime = 6;
    window.dialogOpen = false; window.queueOpen = false;
    window.Dialogs = {isOpen:()=>window.dialogOpen, close:()=>{const open=window.dialogOpen;window.dialogOpen=false;return open;}};
    App.queuePanel = {close:()=>{const open=window.queueOpen;window.queueOpen=false;return open;}};
    App.lyrics = new LyricsPanel(App.player); App.music.bindShortcuts(); App.lyrics.open();`);
  d.getElementById("main").scrollTop = 137;
  const key = (key, target = d.body) => target.dispatchEvent(new w.KeyboardEvent("keydown", {key, bubbles: true, cancelable: true}));
  const expand = () => {
    const button = d.querySelector(".lyrics-expand");
    assert.ok(button, "le panneau propose un bouton Agrandir");
    button.click();
    return button;
  };
  return {w, d, run, key, expand};
}

test("agrandir et réduire conservent les paroles, la lecture et la page", async t => {
  const {w, d, run, expand} = page(t);
  await wait();
  const panel = d.getElementById("lyrics-panel"), body = d.querySelector(".lyrics-body");
  const line = d.querySelector(".lyric-line.current"), main = d.getElementById("main");
  const before = run("requests.length"), position = run("App.player.audio.currentTime");
  const button = expand();
  assert.equal(button.getAttribute("aria-controls"), panel.id);
  assert.equal(button.getAttribute("aria-expanded"), "true");
  assert.equal(button.textContent, "Réduire");
  assert.equal(d.querySelector(".lyrics-escape").hidden, false);
  button.click();
  assert.equal(button.getAttribute("aria-expanded"), "false");
  assert.equal(button.textContent, "Agrandir");
  assert.equal(d.querySelector(".lyrics-escape").hidden, true);
  assert.strictEqual(d.querySelector(".lyrics-body"), body);
  assert.strictEqual(d.querySelector(".lyric-line.current"), line);
  assert.equal(line.textContent, "Deuxième ligne");
  assert.equal(run("requests.length"), before);
  assert.equal(run("App.player.audio.currentTime"), position);
  assert.equal(main.scrollTop, 137);
  assert.equal(main.querySelector("input").value, "Filtre conservé");
  assert.equal(main.querySelector("details").open, true);
  assert.equal(w.document.body.dataset.lyrics, "open");
});

test("Échap réduit les paroles après les dialogues et la file, sans arrêter la lecture", async t => {
  const {d, run, key, expand} = page(t);
  await wait();
  const button = expand();
  run("window.dialogOpen = true"); key("Escape");
  assert.equal(button.getAttribute("aria-expanded"), "true");
  run("window.queueOpen = true"); key("Escape");
  assert.equal(button.getAttribute("aria-expanded"), "true");
  key(" "); assert.equal(run("window.toggled"), true);
  key("Escape");
  assert.equal(button.getAttribute("aria-expanded"), "false");
  assert.strictEqual(d.activeElement, button);
  assert.equal(d.body.dataset.lyrics, "open");
});

test("fermer les paroles ou ouvrir le salon annule le mode agrandi", async t => {
  const {d, run, key, expand} = page(t);
  await wait();
  expand(); key("l");
  assert.equal(d.body.dataset.lyricsExpanded, undefined);
  run("App.lyrics.open()");
  assert.equal(d.querySelector(".lyrics-expand").getAttribute("aria-expanded"), "false");
  const button = expand();
  run("App.chatPanel = {toggle(){App.lyrics.close();}}"); key("c");
  assert.equal(d.body.dataset.lyrics, undefined);
  assert.equal(d.body.dataset.lyricsExpanded, undefined);
  run("App.lyrics.open()"); button.click();
  d.querySelector(".lyrics-head .icon-button").focus();
  d.querySelector(".lyrics-head .icon-button").click();
  assert.equal(d.body.dataset.lyrics, undefined);
  assert.strictEqual(d.activeElement, d.querySelector(".lyrics-toggle"));
});

test("la ligne chantée reste centrée après l’agrandissement et sa transition", async t => {
  const {w, d, expand} = page(t);
  await wait();
  const body = d.querySelector(".lyrics-body"), line = d.querySelector(".lyric-line.current"), scrolls = [];
  Object.defineProperty(body, "clientHeight", {value:400});
  Object.defineProperty(line, "offsetTop", {value:500, configurable:true});
  Object.defineProperty(line, "clientHeight", {value:40});
  body.scrollTo = options => scrolls.push(options.top);
  expand(); await wait();
  assert.ok(scrolls.includes(320), "recentrage même sans nouvel événement de lecture");
  Object.defineProperty(line, "offsetTop", {value:600, configurable:true});
  const event = new w.Event("transitionend");
  Object.defineProperty(event, "propertyName", {value:"width"});
  d.getElementById("lyrics-panel").dispatchEvent(event);
  assert.equal(scrolls.at(-1), 420);
});

test("les paroles simples restent agrandissables avec leur avertissement", async t => {
  const {d, run, expand} = page(t, {plain:"Une ligne\nLa suivante",src:"lyrics.ovh"});
  await wait();
  const line = d.querySelector(".lyric-plain"), before = run("requests.length");
  expand();
  assert.strictEqual(d.querySelector(".lyric-plain"), line);
  assert.ok(d.querySelector(".lyrics-source").textContent.includes("défilement estimé"));
  assert.equal(run("requests.length"), before);
});

test("les mots se colorent à leur horodatage, y compris après un retour en arrière", async t => {
  const {d, run, expand} = page(t, {src: "LRCLIB", synced: "[00:05.80]Un <départ>", timedLines: [
    {text: "Un <départ>", start_ms: 5800, end_ms: 7000, words: [
      {text: "Un ", start_ms: 6000, end_ms: 6300}, {text: "<départ>", start_ms: 6750, end_ms: 7000}]},
    {text: "Et la suite", start_ms: 9000, end_ms: 10000, words: []}
  ]});
  await wait();
  expand();
  const line = d.querySelector(".lyric-line.current");
  const words = [...line.querySelectorAll(".lyric-word")];
  const sung = () => [...d.querySelectorAll(".lyric-line.current .lyric-word.sung")].map(word => word.textContent);
  const seek = time => run(`App.player.audio.currentTime = ${time}; App.bus.emit("player");`);
  assert.equal(line.textContent, "Un <départ>");
  assert.deepEqual(sung(), ["Un "]);
  seek(6.74); assert.deepEqual(sung(), ["Un "]);
  seek(6.75); assert.deepEqual(sung(), ["Un ", "<départ>"]);
  assert.strictEqual(d.querySelectorAll(".lyric-word")[1], words[1]);
  seek(5.95); assert.deepEqual(sung(), []);
  seek(7); assert.equal(d.querySelector(".lyric-line.current"), null);
  seek(8.9); assert.equal(d.querySelector(".lyric-line.current"), null);
  seek(9); assert.equal(d.querySelector(".lyric-line.current").textContent, "Et la suite");
});

test("un mot tenu suit les syllabes horodatées et le défilement suit la ligne repliée", async t => {
  const {d, run} = page(t, {src:"Better Lyrics", timedLines:[{
    text:"Encore ici", start_ms:6000, end_ms:10000, words:[
      {text:"Encore ", start_ms:6000, end_ms:9000, syllables:[
        {text:"En", start_ms:6000, end_ms:6100},
        {text:"core ", start_ms:6100, end_ms:9000}
      ]}, {text:"ici", start_ms:9500}]
  }]});
  await wait();
  const body = d.querySelector(".lyrics-body"), scrolls = [];
  const [held, next] = d.querySelectorAll(".lyric-word");
  const [first, second] = held.querySelectorAll(".lyric-syllable");
  assert.ok(first && second);
  assert.equal(held.textContent, "Encore ");
  Object.defineProperty(held, "offsetTop", {value:100});
  Object.defineProperty(next, "offsetTop", {value:140});
  body.scrollTo = options => scrolls.push(options.top);
  const seek = ms => run(`App.player.audio.currentTime = ${ms} / 1000; App.bus.emit("player");`);
  seek(5999); assert.equal(first.classList.contains("sung"), false);
  seek(6000); assert.ok(first.classList.contains("singing"));
  seek(6099.9); assert.equal(second.classList.contains("sung"), false);
  seek(6100); assert.ok(second.classList.contains("singing"));
  seek(8999.9); assert.ok(second.classList.contains("singing"));
  seek(9000); assert.equal(second.classList.contains("singing"), false);
  assert.ok(second.classList.contains("sung"));
  seek(9499); assert.equal(next.classList.contains("sung"), false);
  const scrollCount = scrolls.length;
  seek(9500); assert.ok(next.classList.contains("sung"));
  assert.deepEqual(scrolls.slice(scrollCount), [140]);
  seek(6099); assert.equal(second.classList.contains("sung"), false);
  assert.equal(scrolls.at(-1), 100);
});

test("une ligne LRC seule s’allume au début indiqué et s’éteint au passage instrumental", async t => {
  const {d, run} = page(t, {synced:"[00:06.10]Première ligne\n[00:07.00]\n[00:09.00]Deuxième ligne",src:"LRCLIB"});
  await wait();
  assert.equal(d.querySelector(".lyric-line.current"), null);
  run('App.player.audio.currentTime = 6.1; App.bus.emit("player")');
  assert.equal(d.querySelector(".lyric-line.current").textContent, "Première ligne");
  run('App.player.audio.currentTime = 7; App.bus.emit("player")');
  assert.equal(d.querySelector(".lyric-line.current").textContent, "♪");
  assert.equal(d.querySelectorAll(".lyric-word").length, 0);
});

test("le suivi mot par mot lit l’horloge entre les événements du lecteur et s’arrête en pause", async t => {
  const {w, d, run} = page(t, {src: "LRCLIB", timedLines: [
    {text: "Un mot", start_ms: 6000, end_ms: 8000, words: [
      {text: "Un ", start_ms: 6000}, {text: "mot", start_ms: 6100}]}
  ]});
  await wait();
  run('App.player.playing = true; App.bus.emit("player"); App.player.audio.currentTime = 6.15;');
  await new Promise(resolve => w.requestAnimationFrame(resolve));
  assert.equal(d.querySelectorAll(".lyric-word.sung").length, 2);
  run('App.player.playing = false; App.bus.emit("player"); App.player.audio.currentTime = 6;');
  await new Promise(resolve => w.requestAnimationFrame(resolve));
  assert.equal(d.querySelectorAll(".lyric-word.sung").length, 2);
});

test("le recentrage respecte la préférence de réduction des animations", async t => {
  const {w, d, expand} = page(t);
  await wait();
  w.matchMedia = query => ({matches:query === "(prefers-reduced-motion: reduce)"});
  const scrolls = [];
  d.querySelector(".lyrics-body").scrollTo = options => scrolls.push(options);
  expand(); await wait();
  assert.ok(scrolls.length);
  assert.equal(scrolls.at(-1).behavior, "instant");
});

test("un changement de titre et une vidéo conservent le mode karaoké", async t => {
  const {d, run, expand} = page(t);
  await wait();
  const frame = d.querySelector("iframe");
  d.body.dataset.video = "on";
  const button = expand();
  run('App.player.current = {id:"s2",title:"Nouveau titre",artist:"Artiste"}; App.bus.emit("player")');
  await wait();
  assert.equal(button.getAttribute("aria-expanded"), "true");
  assert.equal(d.querySelector(".lyrics-song").textContent, "Nouveau titre — Artiste");
  assert.strictEqual(d.querySelector("iframe"), frame);
  assert.equal(d.body.dataset.video, "on");
});

test("Better Lyrics facultatif, mémorisé et sans nouvelle demande d’anecdotes", async t => {
  const {w, d, run} = page(t);
  await wait();
  const option = d.querySelector(".lyrics-better");
  assert.equal(option.checked, false);
  run('App.api.get = async (url, params) => { requests.push(url); window.params = params; return {src:"Better Lyrics", synced:"[00:00]Test"}; }');
  option.click();
  await wait();
  assert.equal(w.params.better, "1");
  assert.equal(run('App.local.get("betterLyrics")'), true);
  assert.match(d.querySelector(".lyrics-source").textContent, /Better Lyrics/);
  assert.equal(w.requests.filter(url => url === "/api/facts").length, 1);
});

test("l’option enrichie garde le suivi à la ligne quand seuls ses temps sont connus", async t => {
  const {d} = page(t, {src:"LRCLIB", synced:"[00:05]Un autre jour\n[00:08]Suite"});
  await wait();
  d.querySelector(".lyrics-better").click();
  await wait();
  assert.equal(d.querySelectorAll(".lyric-word").length, 0);
  assert.equal(d.querySelector(".lyric-line.current").textContent, "Un autre jour");
});

test("les vrais temps restent prioritaires et les paroles simples ne sont pas estimées", async t => {
  const {d, w} = page(t, {src:"Better Lyrics", timedLines:[{text:"Ici", start_ms:5000,
    words:[{text:"Ici", start_ms:7000}]}]});
  await wait();
  const option = d.querySelector(".lyrics-better");
  option.click();
  await wait();
  assert.equal(d.querySelectorAll(".sung").length, 0);
  assert.doesNotMatch(d.querySelector(".lyrics-source").textContent, /estimée/);
  w.response = {src:"lyrics.ovh", plain:"Un autre jour"};
  option.click();
  option.click();
  await wait();
  assert.equal(d.querySelectorAll(".lyric-word").length, 0);
  assert.ok(d.querySelector(".lyric-plain"));
});
