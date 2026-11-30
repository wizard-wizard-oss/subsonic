// Les cartes, leurs images et les mises à jour locales utilisent le vrai composant.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {JSDOM} = require(process.argv[2] || "jsdom");
const dom = new JSDOM("<main></main><section class='press'></section>", {url: "https://music.example/#/news", runScripts: "outside-only"});
const w = dom.window, d = w.document;
const run = source => vm.runInContext(source, dom.getInternalVMContext());
const load = name => run(fs.readFileSync(path.join(__dirname, "../src/web-pc/static/js/" + name + ".js"), "utf8"));
const article = (id, imageUrl = "") => ({id, feedId: 1, feed: "Journal <b>musical</b>", title: "Disque <img src=x onerror=bad()>",
  summary: "Résumé <script>bad()</script>", link: "https://journal.example/" + id, publishedAt: 100 + id, imageUrl});
let shown = true, next = false, navigate = 0;
w.read = async url => {
  if (url === "/api/news/feeds") return {feeds: [{id: 1, title: "Journal", shown, articles: 3, canRemove: true}]};
  if (url === "/api/news/artist") return {articles: [article(1, "/api/news/image?id=1")]};
  return next ? {articles: [article(3)], more: false} : {articles: shown ? [article(1, "/api/news/image?id=1"), article(2)] : [], more: shown};
};
w.write = async (url, data) => { shown = data.shown; return {}; };
load("core"); load("icons");
run(`const Views={}; App.texts={"news.title":"Actualités","news.more":"Afficher plus","news.read":"Lire l’article",
  "news.image_missing":"{source}","news.date_unknown":"Date inconnue","news.empty":"Aucun article","artist.press":"Dans la presse"};
  App.api.get=window.read; App.api.post=window.write; App.music={navigate(){window.navigated();}};`);
w.navigated = () => { navigate++; };
load("news");
const tick = () => new Promise(resolve => setTimeout(resolve, 0));
(async () => {
  await run('News.view.render(document.querySelector("main"), {})');
  const first = d.querySelector(".news-article"), image = first.querySelector("img");
  assert.ok(image, "une image du flux accompagne la carte");
  assert.equal(image.getAttribute("src"), "/api/news/image?id=1");
  assert.equal(image.getAttribute("loading"), "lazy");
  assert.equal(d.querySelectorAll(".news-image-fallback").length, 1);
  assert.equal(d.querySelector(".news-title").textContent, article(1).title);
  assert.equal(d.querySelectorAll("script, .news-summary img").length, 0);
  image.dispatchEvent(new w.Event("error"));
  assert.equal(first.querySelector("img"), null);
  assert.equal(d.querySelector(".news-article"), first, "l'échec d'une image ne recrée pas les cartes");
  next = true;
  d.querySelector(".news-more").click(); await tick(); await tick();
  assert.equal(d.querySelectorAll(".news-article").length, 3);
  assert.equal(d.querySelector(".news-article"), first, "la pagination conserve les cartes déjà présentes");
  next = false;
  const heading = d.querySelector("main h1"), filter = d.querySelector(".news-show");
  filter.click(); await tick(); await tick();
  assert.equal(navigate, 0, "masquer un flux ne reconstruit pas la page");
  assert.equal(d.querySelector("main h1"), heading);
  assert.equal(d.querySelector(".news-show"), filter);
  assert.equal(d.querySelectorAll("main .news-article").length, 0);
  filter.click(); await tick(); await tick();
  await run('News.pressSection(document.querySelector(".press"), "Artist", {})');
  assert.ok(d.querySelector(".press .news-article img"));
  // Ajouter un flux reste dans « Tout » et recharge les pages par date, sans grouper par source.
  const oldHeading = d.querySelector('main h1'), management = d.querySelector('.news-management');
  management.open = true;
  const oldInput = d.querySelector('.news-address');
  const dated = (id, feedId, publishedAt) => ({...article(id), feedId, publishedAt});
  const pages = [
    {articles: [dated(10, 1, 300), dated(20, 2, 200)], more: true},
    {articles: [dated(11, 1, 100), dated(21, 2, 0)], more: false}
  ];
  const requests = [];
  w.read = async (url, params) => {
    if (url === '/api/news/feeds') return {feeds: [1, 2].map(id => ({id, title: 'Journal ' + id, shown: true, articles: 2}))};
    requests.push(params);
    return pages[params.beforeId ? 1 : 0];
  };
  w.write = async () => ({feed: {id: 2, title: 'Journal 2'}});
  run('App.api.get=window.read; App.api.post=window.write; App.toast=()=>{}');
  oldInput.value = 'https://journal2.example/feed';
  d.querySelector('.news-add').dispatchEvent(new w.Event('submit', {bubbles: true, cancelable: true}));
  await tick(); await tick();
  assert.equal(w.location.hash, '#/news', 'ajouter un flux garde le fil commun');
  assert.deepEqual([...d.querySelectorAll('main .news-article')].map(row => row.dataset.id), ['10', '20', '11', '21']);
  assert.equal(d.querySelector('main h1'), oldHeading);
  assert.equal(d.querySelector('.news-address'), oldInput);
  assert.equal(management.open, true);
  assert.equal(d.querySelectorAll('.news-feed').length, 3);
  assert.equal(requests[1].beforeId, 20, 'les pages sont rechargées avec le nouveau curseur');
  assert.ok(requests.every(params => !params.feed), 'pas de filtre sur le seul flux ajouté');
  assert.ok(d.querySelector('[data-id="21"] .news-meta').textContent.includes('Date inconnue'));
  console.log("OK presse : images, repli, texte sûr, pagination et mise à jour locale");
  w.close();
})().catch(error => { console.error(error); w.close(); process.exitCode = 1; });
