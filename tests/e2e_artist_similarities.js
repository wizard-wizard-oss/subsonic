const assert = require("node:assert/strict"), fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const {JSDOM} = require(process.argv[2] || "jsdom");
const dom = new JSDOM("<main></main>", {url: "https://music.example/", runScripts: "outside-only"});
const {document} = dom.window;
const main = document.querySelector("main");
const run = code => vm.runInContext(code, dom.getInternalVMContext());
const web = path.join(__dirname, "../src/web-pc");
const source = name => fs.readFileSync(path.join(web, "static/js/" + name + ".js"), "utf8");

function setup() {
  for (const script of ["core", "icons", "stars", "song-columns", "page-sections", "artist-profile"]) run(source(script));
  // Charger le composant comme sur le site.
  if (fs.readFileSync(path.join(web, "index.html"), "utf8").includes("/static/js/similar-artists.js?")) {
    run(source("similar-artists"));
  }
  run(source("views"));
  run(`
    App.songColumns = [];
    App.texts = {
      "artist.similar": "Artistes similaires",
      "artist.similar_to": "Artistes similaires à {name}",
      "artist.similar_loading": "Recherche en cours",
      "artist.similar_empty": "Aucun artiste similaire dans votre bibliothèque.",
      "artist.similar_retry": "Réessayer",
      "artist.similar_more": "Afficher plus",
      "artist.similar_less": "Réduire",
      "artist.similar_source_lastfm": "Last.fm conservé",
      "artist.similar_source_musicbrainz": "MusicBrainz : styles communs"
    };
    const ListenLaterUI = {actions: () => null};
    const AlbumExploration = {artistPanel: () => null, panel: () => null};
    const ArtistImages = {get: async () => ({})};
    const News = {pressSection() {}};
    class ArtistDiscography {
      root = PageSections.section("artist-discography");
      relations = PageSections.section("artist-members");
      destroy() {}
    }
    const DiscogsCredits = {Album: class {
      root = PageSections.section("album-discogs");
      labels = PageSections.section("album-labels");
    }};
    class ChatThread {
      element = App.el("input", {value: "kept"});
      load() {}
      destroy() {}
    }
    window.artist = {id: "folder-artist", id3Id: "seed", name: "Dossier artiste", albums: []};
    window.album = {id: "album", artistId: "folder-artist", artist: "Dossier artiste",
      id3ArtistId: "seed", id3ArtistName: "Artiste crédité", name: "Un album", songs: []};
    window.similarIds = [];
    window.answerSimilar = () => new Promise(resolve => window.finishSimilar = resolve);
    App.api.get = async (url, params) => {
      switch (url) {
        case "/api/artist": return artist;
        case "/api/album": return album;
        case "/api/artist/bio": return {};
        case "/api/artist/top": return {songs: []};
        case "/api/artist/similar": similarIds.push(params.id); return answerSimilar();
        default: throw new Error(url);
      }
    };
  `);
}

let chipsPerRow = 2;
let resize;
dom.window.ResizeObserver = class {
  constructor(callback) { this.callback = callback; }
  observe(target) { resize = width => this.callback([{target, contentRect: {width}}]); }
  disconnect() { resize = undefined; }
};
// jsdom ne calcule pas la géométrie des pastilles.
Object.defineProperty(dom.window.HTMLElement.prototype, "offsetTop", {get() {
  const index = Array.from(this.parentElement.children).indexOf(this);
  return Math.floor(index / chipsPerRow) * 32;
}});
const section = () => main.querySelector("section.similar");
const visibleChips = () => Array.from(section().querySelectorAll("a.chip:not([hidden])"));
const sample = {artists: [
  {id: "near/1", name: "<img src=x onerror=alert(1)>", albumCount: 2,
    sourceKeys: ["artist.similar_source_lastfm", "artist.similar_source_musicbrainz"]},
  ...Array.from({length: 4}, (_, i) => ({id: "near" + i, name: "Artiste " + i}))
], complete: true};

async function render(view) {
  const route = {id: view, stale: false};
  await run("Views." + view).render(main, route);
  return route;
}

async function settle(code) {
  run(code);
  await new Promise(resolve => setImmediate(resolve));
}

(async () => { try {
  setup();
  const artistRoute = await render("artist");
  assert.equal(main.querySelector(".artist-actions").nextElementSibling, section());
  assert.equal(section().querySelector("h2").textContent, "Artistes similaires");
  assert.match(section().textContent, /Recherche en cours/);
  await settle("finishSimilar(" + JSON.stringify(sample) + ")");
  assert.equal(visibleChips().length, 4);
  const [chip] = visibleChips();
  assert.equal(chip.title, "Last.fm conservé · MusicBrainz : styles communs");
  assert.match(chip.textContent, /<img src=x onerror=alert\(1\)>/);
  assert.equal(chip.querySelector("img"), null);
  assert.equal(chip.getAttribute("href"), "#/artist/near%2F1");
  const more = section().querySelector("button");
  assert.equal(more.textContent, "Afficher plus");
  assert.equal(more.getAttribute("aria-expanded"), "false");
  more.click();
  assert.equal(more.getAttribute("aria-expanded"), "true");
  assert.equal(visibleChips().length, 5);
  assert.equal(document.activeElement, visibleChips()[4]);
  more.click();
  assert.equal(visibleChips().length, 4);

  chipsPerRow = 1;
  resize(220);
  assert.equal(visibleChips().length, 2);
  chipsPerRow = 3;
  resize(900);
  assert.equal(visibleChips().length, 5);
  assert.equal(more.hidden, true);
  artistRoute.stale = true;
  run("Views.artist.destroy()");
  assert.equal(resize, undefined);

  chipsPerRow = 2;
  const albumRoute = await render("album");
  const comments = main.querySelector(".comments input");
  assert.equal(main.querySelector(".album-actions").nextElementSibling, section());
  assert.equal(section().querySelector("h2").textContent, "Artistes similaires à Artiste crédité");
  assert.match(main.querySelector(".album-artist-link").getAttribute("href"), /folder-artist$/);
  assert.equal(run("similarIds.join(',')"), "seed,seed");
  await settle("finishSimilar({artists: [], complete: false})");
  const retry = section().querySelector("button");
  assert.equal(retry.textContent, "Réessayer");
  retry.click();
  await settle("finishSimilar({artists: [], complete: true})");
  assert.match(section().textContent, /Aucun artiste similaire/);
  assert.equal(main.querySelector(".comments input"), comments);
  assert.equal(comments.value, "kept");
  albumRoute.stale = true;
  run("Views.album.destroy()");

  run('album.id3ArtistId = ""');
  await render("album");
  assert.equal(section(), null);
  assert.equal(run("similarIds.join(',')"), "seed,seed,seed");
  run("Views.album.destroy()");

  const pending = await render("artist");
  pending.stale = true;
  run("Views.artist.destroy()");
  const oldSection = section();
  await settle("finishSimilar(" + JSON.stringify(sample) + ")");
  assert.equal(oldSection.querySelector("a.chip"), null);
  console.log("OK artistes similaires : deux fiches, lignes adaptées, états et navigation");
} catch (error) { console.error(error); process.exitCode = 1; } finally { dom.window.close(); } })();
