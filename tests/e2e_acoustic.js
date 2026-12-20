const assert = require("node:assert/strict");
const fs = require("node:fs");
const {JSDOM} = require(process.argv[2] || "jsdom");
const dom = new JSDOM("<main></main>", {runScripts:"outside-only"});
const w = dom.window;
w.eval(fs.readFileSync("src/web-pc/static/js/core.js", "utf8") + "\nwindow.App = App;");
w.Views = {};
w.eval(["acoustic-session","acoustic"].map(name => fs.readFileSync("src/web-pc/static/js/"+name+".js","utf8")).join("\n"));
w.App.user = {isAdmin:false};
w.Views.acoustic.render(w.document.querySelector("main"), {});
assert.equal(w.document.querySelectorAll("button").length, 0);
w.App.user.isAdmin = true;
Object.assign(w.App.texts, {
  "acoustic.analysed": "{analysed} titres analysés",
  "acoustic.work": "{remaining} titres à traiter",
  "acoustic.inventory": "{known} titres repérés",
  "acoustic.storage": "{free} Gio libres sur {total} Gio",
  "acoustic.server_contributor": "Serveur Subsonic",
  "acoustic.contributor_rate": "{label} · {tracksRate} titres/min · {passagesRate} passages/min"
});
const offsets = [];
let assigned = false, saved = false;
w.AcousticAudio = class {
  async initialize() {}
  async open() { return 600; }
  async capture(start, seconds) { assert.equal(start, offsets.length*15); assert.equal(seconds,5); offsets.push(start); return [1]; }
  async request() { return {vector:[0.5],features:[.3,.5,.5],tags:[.8],melMean:[.1],melVariance:[.2],chroma:[.3],envelope:[.4]}; }
  close() { this.stopped = true; }
};
w.App.api.get = async (path, params) => {
  if (path.endsWith("pairs")) return {pairs:[{similarity:95,differentGenre:true,songs:[{id:"a",title:"A",artist:"Can",genre:"Rock"},{id:"b",title:"B",artist:"Fela",genre:"Afrobeat"}]}]};
  if (path.endsWith("contributors")) return {count:2,tracksRate:7,passagesRate:70,devices:[{id:"a".repeat(32),tracksRate:4,passagesRate:40},{id:"b".repeat(32),tracksRate:3,passagesRate:30,server:true}],unidentified:0};
  if (path.endsWith("progress")) return {done:4,detailed:saved ? 3 : 2,total:7,known:6,failed:1,analysed:5,usable:4,remaining:saved ? 2 : 3,scanning:true,storage:{freeBytes:14*1024**3,totalBytes:36*1024**3,databaseBytes:1024**3,minimumFreeBytes:4*1024**3,paused:false}};
  const id = params?.song ? "neighbor" : "seed";
  return {songs:[{id, title:id, artist:"Artiste"}]};
};
w.App.api.post = async (path, data) => {
  if (path === "/api/acoustic/v4/passage") { assert.equal(data.song, "s1"); assert.match(data.device,/^[0-9a-f]{32}$/); assert.deepEqual(data.tags,[.8]); assert.deepEqual(data.melMean,[.1]); assert.deepEqual(data.envelope,[.4]); saved = data.index === 39; return {status:saved ? "saved":"more"}; }
  assert.equal(path, "/api/acoustic/v4/next");
  if (assigned) throw new Error("batch exceeded");
  assigned = true;
  return {status:"work", interval:15, seconds:5, job:{song:"s1",token:"test",passage:0,duration:600}};
};
const pause = () => new Promise(resolve => setTimeout(resolve, 0));
async function exercise() {
  w.Views.acoustic.render(w.document.querySelector("main"), {});
  await pause();
  assert.equal(w.document.querySelector("progress").value, 2);
  assert.equal(w.document.querySelector("progress").max, 7);
  assert.match(w.document.querySelector("main").textContent, /5 titres analysés/);
  assert.match(w.document.querySelector("main").textContent, /3 titres à traiter/);
  assert.match(w.document.querySelector("main").textContent, /6 titres repérés/);
  assert.match(w.document.querySelector(".acoustic-storage").textContent, /14 Gio libres sur 36 Gio/);
  assert.equal(w.document.querySelectorAll(".acoustic-contributors li").length, 2);
  assert.match(w.document.querySelector(".acoustic-contributors").textContent,/Serveur Subsonic · 3 titres\/min · 30 passages\/min/);
  assert.equal(w.document.querySelectorAll(".acoustic-examples audio").length, 2);
  const batch = w.document.querySelector("input[type=number]");
  assert.equal(batch.value, "30");
  batch.value = "1";
  w.document.querySelector("button.primary").click();
  await pause();
  assert.ok(saved);
  assert.equal(w.document.querySelector("progress.acoustic-local").value, 1);
  assert.equal(w.document.querySelector(".acoustic-rate").dataset.passages, "40");
  assert.ok(w.document.querySelector("input[type=checkbox]"), "filtre par artiste disponible");
  assert.equal(w.document.querySelector("progress").value, 3);
  const buttons = w.document.querySelectorAll("section:last-child button");
  buttons[0].click(); await pause();
  buttons[1].click(); await pause();
  assert.match(w.document.querySelector("section:last-child").querySelectorAll("audio")[1].src, /id=neighbor/);
}
exercise().finally(() => w.close());

// Mode rapide : mélange des deux canaux et extraction de la tranche à la bonne position.
w.eval(fs.readFileSync("src/web-pc/static/js/acoustic-audio.js","utf8")+"\nwindow.AudioAnalyserClass = AcousticAudio;");
const analyser = Object.create(w.AudioAnalyserClass.prototype);
analyser.input = {rate:2};
analyser.decoded = {numberOfChannels:2, length:8, getChannelData(channel){
  return channel ? Float32Array.of(0,0,2,2,4,4,6,6) : Float32Array.of(0,0,0,0,2,2,4,4);
}};
assert.deepEqual(Array.from(analyser.decodedPassage(2,1)), [3,3]);
