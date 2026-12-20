// Un mix ouvert depuis une fiche crée et affiche une vraie playlist à quatre niveaux.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {JSDOM} = require(process.argv[2] || "jsdom");

const dom = new JSDOM('<main></main><div id="dialog-root"></div><div id="toasts"></div>',
  {url: "https://music.example/#/mix/ar1", runScripts: "outside-only"});
const {document, location} = dom.window;
const run = code => vm.runInContext(code, dom.getInternalVMContext());
const load = name => run(fs.readFileSync(path.join(__dirname, "../src/web-pc/static/js", name + ".js"), "utf8"));

async function until(test) {
  for (let i = 0; i < 50; i++) {
    if (test()) return;
    await new Promise(resolve => setTimeout(resolve, 10));
  }
  assert.ok(test(), "la réponse attendue est arrivée");
}

(async () => {
  for (const script of ["core", "icons", "dialogs", "views", "playlists", "mix"]) load(script);
  run(`
    App.user = {roles: ["stream", "playlist"]};
    App.player = {playList() { throw new Error("Une sauvegarde ne lance pas la lecture"); }};
    var requests = [], listed = [], releaseBuild;
    App.api.get = async (url, params) => {
      if (url === "/api/mix/genres") return {genres: [], options: {
        defaultDepth: 4, depths: [1, 2, 3, 4], defaultSize: 60, sizes: [30, 60, 100], decades: []}};
      if (url === "/api/artist") {
        if (params.id !== "ar1") throw new Error("Artiste de départ inattendu");
        return {id3Id: "ar1", name: "Negazione"};
      }
      if (url === "/api/playlists") return {playlists: [{id: "pl1", name: "Mon mix"}]};
      throw new Error(url);
    };
    App.api.post = async (url, body) => {
      requests.push({url, body});
      if (url === "/api/mix/build") {
        await new Promise(resolve => { releaseBuild = resolve; });
        return {name: "Mix Negazione", songs: [{id: "s4"}, {id: "s1"}]};
      }
      if (url === "/api/playlist/create") return {playlist: {id: "pl1", name: body.name}};
      throw new Error(url);
    };
    App.bus.on("playlists", items => { listed = items; });
    var route = {id: "ar1"};
  `);
  await run('Views.mix.render(document.querySelector("main"), route)');
  await until(() => document.querySelector(".mix-seed-chosen"));
  document.querySelector(".mix-save").click();
  assert.ok(document.querySelector(".mix-save").disabled);
  assert.ok(document.querySelector(".toast.loading-indicator"), "loader pendant le calcul côté serveur");
  assert.equal(run("requests[0].body.depth"), 4);
  assert.equal(run("requests[0].body.seedArtistId"), "ar1");
  run("releaseBuild()");
  await until(() => document.querySelector(".dialog-input"));
  assert.equal(document.querySelector(".toast.loading-indicator"), null, "loader retiré avant le choix du nom");
  document.querySelector(".dialog-input").value = "Mon mix";
  document.querySelector(".dialog-ask button.primary").click();
  await until(() => !document.querySelector(".mix-save").disabled);
  assert.equal(run("requests[1].url"), "/api/playlist/create");
  assert.equal(run("requests[1].body.name"), "Mon mix");
  assert.equal(run("requests[1].body.songIds.join()"), "s4,s1");
  assert.equal(run("listed[0]?.id"), "pl1", "la playlist apparaît sans recharger la liste");
  assert.equal(location.hash, "#/playlist/pl1", "la playlist créée s’ouvre");

  // Quitter la vue pendant le calcul ne doit pas faire surgir une boîte de dialogue.
  location.hash = "#/mix/ar1";
  await run('route = {id: "ar1"}; Views.mix.render(document.querySelector("main"), route)');
  await until(() => document.querySelector(".mix-seed-chosen"));
  document.querySelector(".mix-save").click();
  run("route.stale = true; releaseBuild()");
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(document.querySelector(".dialog-input"), null);
  assert.equal(run("requests.length"), 3);
  assert.equal(document.querySelector(".toast.loading-indicator"), null, "loader retiré quand la requête de l'ancienne page se termine");
  run(`var rejectPlaylist; App.api.get = () => new Promise((resolve,reject) => { rejectPlaylist = reject; });
    var pendingPlaylist = Views.playlist.render(document.querySelector("main"), {id:"pl1"});`);
  assert.equal(document.querySelector("main .loading-indicator")?.textContent, "playlist.loading_tracks");
  run('rejectPlaylist(new Error("network"))');
  await run('pendingPlaylist');
  assert.equal(document.querySelector("main .loading-indicator"), null);
  assert.ok(document.querySelector(".page-error"));
  console.log("OK mix à quatre niveaux : enregistrement, liste actualisée, ouverture et navigation concurrente");
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => dom.window.close());
