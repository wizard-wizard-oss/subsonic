// Vote annuel des albums : page de vote, brouillon, validation, résultats et éditions, sur le vrai site.
// Usage : node tests/e2e_votes.js PORT [jsdom]   (serveur : tests.e2e_webapp_harness ; alice est admin, bob vote)
const assert = require("node:assert/strict");
const http = require("node:http");
const {JSDOM} = require(process.argv[3] || "jsdom");
const base = "http://127.0.0.1:" + process.argv[2];
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const agent = new http.Agent({keepAlive: true, maxSockets: 6});
const EXTRA = 888888, MISSING = 999999;          // album ajouté à la réponse ; album absent de la campagne

function client() {
  const jar = {cookie: ""};
  const request = (url, options = {}) => new Promise((resolve, reject) => {
    const headers = Object.assign({}, options.headers, {Cookie: jar.cookie});
    const call = http.request(new URL(url, base), {method: options.method || "GET", headers, agent}, response => {
      const cookie = response.headers["set-cookie"];
      if (cookie) jar.cookie = cookie[0].split(";")[0];
      let body = "";
      response.setEncoding("utf8");
      response.on("data", part => { body += part; });
      response.on("end", () => resolve({
        ok: response.statusCode >= 200 && response.statusCode < 300, status: response.statusCode,
        json: async () => JSON.parse(body), text: async () => body,
        headers: {get: name => response.headers[name.toLowerCase()]}
      }));
    });
    call.on("error", reject);
    call.end(options.body);
  });
  const post = async (url, body) => {
    const response = await request(url, {method: "POST", headers: {
      "Content-Type": "application/json", "X-Requested-With": "pmw"}, body: JSON.stringify(body)});
    assert.equal(response.status, 200, url + " " + await response.text());
    return response.json();
  };
  return {jar, request, post};
}

const day = offset => new Date(Date.now() + offset * 86400000).toISOString().slice(0, 10);

/** Campagne de 3 albums ouverte par alice ; `ballots` : [client, ordre des index d'albums]. */
async function campaign(alice, title, year, ballots = [], close = true) {
  const created = await alice.post("/api/votes/admin/create", {title, year, topSize: 3, opensOn: day(-3),
    closesOn: day(30), resultsVisibility: "on_close"});
  const albums = [];
  for (const subsonicAlbumId of ["al1", "al2", "al3"]) {
    albums.push((await alice.post("/api/votes/admin/album/add", {id: created.id, subsonicAlbumId})).id);
  }
  await alice.post("/api/votes/admin/open", {id: created.id});
  for (const [voter, order] of ballots) {
    await voter.post("/api/votes/ballot", {campaignId: created.id, albumIds: order.map(index => albums[index])});
  }
  if (close) await alice.post("/api/votes/admin/close", {id: created.id});
  return {id: created.id, albums};
}

(async () => {
  const alice = client(), bob = client(), charlie = client();
  for (const [person, username, password] of [[alice, "alice", "secret"], [bob, "bob", "pw2"], [charlie, "charlie", "pw3"]]) {
    assert.equal((await person.request("/api/login", {method: "POST", headers: {"Content-Type": "application/json",
      "X-Requested-With": "pmw"}, body: JSON.stringify({username, password})})).status, 200);
  }
  const errors = [], posts = [], gets = [];
  let extraAlbum = false, noCampaign = false, actor = bob, slowQuery = null;
  const json = data => ({ok: true, status: 200, json: async () => data, text: async () => JSON.stringify(data),
                         headers: {get: () => "application/json"}});
  const dom = await JSDOM.fromURL(base + "/#/versions", {
    runScripts: "dangerously", resources: "usable", pretendToBeVisual: true,
    beforeParse(window) {
      window.fetch = (url, options = {}) => {
        if (options.method === "POST") posts.push({url: String(url), body: JSON.parse(options.body || "{}")});
        // Base sans aucune campagne (brouillon de la migration supprimé) : la liste des éditions est vide.
        if (noCampaign && String(url).startsWith("/api/votes/editions")) return Promise.resolve(json({campaigns: [], nextBefore: null}));
        if (options.method !== "POST") gets.push(String(url));
        const address = new URL(String(url), base), page = address.pathname === "/api/votes/albums";
        // Recherche ralentie (réponse périmée) : la réponse arrive après celle d'une recherche plus récente.
        const late = slowQuery !== null && page && address.searchParams.get("q") === slowQuery;
        const answer = late ? delay(700).then(() => actor.request(url, options)) : actor.request(url, options);
        // Album ajouté à la première page de la grille (pas à une lecture par identifiants) : le top déborde.
        if (!extraAlbum || !page || address.searchParams.has("ids") || address.searchParams.get("offset") !== "0") return answer;
        return answer.then(response => Object.assign({}, response, {json: async () => {
          const data = await response.json();
          data.albums.push({id: EXTRA, subsonicId: "", title: "Extra", artist: "Someone", year: 2026, hasCover: false});
          data.total += 1;
          return data;
        }}));
      };
      window.EventSource = class { addEventListener() {} close() {} };
      window.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
      window.Element.prototype.scrollIntoView = function () {};
      window.HTMLMediaElement.prototype.play = () => Promise.resolve();
      window.HTMLMediaElement.prototype.pause = function () {};
      window.HTMLMediaElement.prototype.load = function () {};
      window.addEventListener("error", event => errors.push(event.message));
    }
  });
  const window = dom.window, document = window.document;
  const $ = selector => document.querySelector(selector);
  const $$ = selector => [...document.querySelectorAll(selector)];
  const until = async (test, name) => {
    for (let attempt = 0; attempt < 200; attempt++) { if (test()) return; await delay(50); }
    throw new Error("Timed out: " + name + "; main=" + $("#main").textContent.slice(0, 500));
  };
  const navigate = async (hash, test) => { window.location.hash = hash; await until(test, hash); };
  const card = id => $('.votes-card[data-album-id="' + id + '"]');
  const top = () => $$(".votes-top-item").map(item => Number(item.dataset.albumId));
  const message = () => $(".votes-message").textContent;
  try {
    await until(() => !$("#app").hidden && window.eval("typeof VotesUI") === "object", "application");
    const VotesUI = window.eval("VotesUI");

    // Juste après le déploiement, la base ne contient que le brouillon « Meilleurs albums 2026 » de la migration :
    // invisible pour un non-admin (« Aucune campagne », pas de lien) ; un admin trouve l'écran d'administration.
    await navigate("#/votes", () => /Aucune campagne/.test($("#main").textContent));
    assert.equal($(".votes-admin-link"), null, "pas de lien Administrer pour un non-admin, même sans campagne");
    actor = alice;
    window.eval("App.user = Object.assign({}, App.user, {isAdmin: true})");
    const adminFromVotes = async () => {
      await navigate("#/versions", () => !/Aucune campagne/.test($("#main").textContent));
      await navigate("#/votes", () => $(".votes-admin-link"));
      assert.match($("#main").textContent, /Aucune campagne/, "un brouillon n'est pas la campagne en cours");
      $(".votes-admin-link").click();
      await until(() => window.location.hash === "#/votes/admin" && $(".votes-admin-new"), "liste admin");
      await delay(100);
    };
    await adminFromVotes();
    await until(() => $$(".votes-admin-row").length === 1, "brouillon de la migration");
    assert.match($(".votes-admin-row").textContent, /Meilleurs albums 2026/);
    assert.match($(".votes-admin-row .votes-admin-state").textContent, /Brouillon/);
    // Aucune campagne du tout (brouillon supprimé) : le lien mène toujours à la liste, vide.
    noCampaign = true;
    await adminFromVotes();
    assert.equal($$(".votes-admin-row").length, 0);
    noCampaign = false;
    actor = bob;
    window.eval("App.user = Object.assign({}, App.user, {isAdmin: false})");
    console.log("OK brouillon seul ou aucune campagne : lien Administrer pour un admin seulement");

    for (let index = 1; index <= 20; index++) await campaign(alice, "Archive " + index, 2000 + index);
    const past = await campaign(alice, "Top 2025", 2025, [[alice, [0, 1, 2]], [charlie, [0, 2, 1]]]);
    const current = await campaign(alice, "Top <b>x</b>", 2026, [], false);
    const [a1, a2, a3] = current.albums;
    extraAlbum = true;
    const link = $('.topnav a[href="#/votes"]');
    assert.ok(link, "entrée de menu Votes");
    assert.match(link.textContent, /Votes/);
    assert.match(link.previousElementSibling.getAttribute("href"), /^#\/listen-later/, "Votes suit À écouter");

    // (i) Le brouillon (API publique pour l'accueil) ignore un album absent de la campagne.
    VotesUI.addToDraft(current.id, MISSING, 3);
    VotesUI.addToDraft(current.id, a2, 3);
    assert.deepEqual([...VotesUI.draft(current.id)], [MISSING, a2]);
    const owner = window.eval("App.user.id");
    assert.ok(window.localStorage.getItem("pmw.votes.draft." + owner + "." + current.id), "brouillon rangé par compte et campagne");
    await navigate("#/votes", () => card(a1) && top().length);
    assert.deepEqual(top(), [a2], "l'album absent du brouillon est ignoré");
    assert.match($(".votes-top-item").textContent, /3 points/);
    assert.match($(".votes-top h2").textContent, /Mon top 3/);
    assert.equal($(".votes-top p.muted").textContent,
      "Ajoutez les albums à votre top dans l’ordre de votre préférence avec le bouton sous chaque carte. Pour retirer un album, utilisez « Retirer de mon top » ou cliquez sur sa ligne dans votre top.");
    // Un identifiant d'album réutilisé ne ressert pas la pochette d'un autre album depuis le cache.
    assert.equal(card(a1).querySelector("img").getAttribute("src"),
      "/api/votes/cover?campaign=" + current.id + "&album=" + a1 + "&v=al1");
    console.log("OK menu, brouillon filtré");

    // Navigateur partagé : un autre compte (sans vote enregistré) ne voit pas le brouillon du premier.
    window.eval("App.user = Object.assign({}, App.user, {id: App.user.id + 1000})");
    assert.deepEqual([...VotesUI.draft(current.id)], [], "aucun brouillon pour l'autre compte");
    await navigate("#/versions", () => !$(".votes-grid"));
    await navigate("#/votes", () => card(a1) && $$(".votes-top-empty").length === 3);
    assert.deepEqual(top(), [], "le top de l'autre compte est vide");
    window.eval("App.user = Object.assign({}, App.user, {id: " + owner + "})");
    assert.deepEqual([...VotesUI.draft(current.id)], [MISSING, a2], "le brouillon du premier compte est intact");
    await navigate("#/versions", () => !$(".votes-grid"));
    await navigate("#/votes", () => card(a1) && top().length === 1);
    assert.deepEqual(top(), [a2]);
    console.log("OK brouillon propre à chaque compte");

    // « + » de l'accueil avec un top déjà complet : rien n'est ajouté, la page de vote le dit une fois en arrivant.
    window.eval("App.user = Object.assign({}, App.user, {id: App.user.id + 2000})");
    for (const id of [a1, a2, a3]) assert.equal(VotesUI.addToDraft(current.id, id, 3), true);
    assert.equal(VotesUI.addToDraft(current.id, EXTRA, 3), false, "top complet : refusé");
    assert.deepEqual([...VotesUI.draft(current.id)], [a1, a2, a3]);
    await navigate("#/versions", () => !$(".votes-grid"));
    await navigate("#/votes", () => card(a1) && top().length === 3);
    assert.equal(message(), "Votre top 3 est complet : retirez un album pour en choisir un autre.");
    await navigate("#/versions", () => !$(".votes-grid"));
    await navigate("#/votes", () => card(a1) && top().length === 3);
    assert.equal(message(), "", "le message ne s'affiche qu'une fois");
    VotesUI.clearDraft(current.id);
    window.eval("App.user = Object.assign({}, App.user, {id: " + owner + "})");
    await navigate("#/versions", () => !$(".votes-grid"));
    await navigate("#/votes", () => card(a1) && top().length === 1);
    console.log("OK top complet depuis l'accueil : message à l'arrivée");

    // (e) Un titre venu de l'admin reste du texte.
    assert.equal($(".votes-head h1").textContent, "Top <b>x</b>");
    assert.equal($(".votes-head h1 b"), null);
    // (g) Résultats « à la clôture » : le serveur répond « pas encore ».
    await until(() => $(".votes-results-hidden"), "résultats masqués");
    assert.match($(".votes-results-hidden").textContent, /clôture/);
    console.log("OK titre en texte, résultats masqués");

    // (a) + (j) : ajout, retrait, sans redessiner la page.
    const heading = $(".votes-head h1"), grid = $(".votes-grid"), firstCard = card(a1), results = $(".votes-results");
    card(a1).querySelector(".votes-card-pick").click();
    assert.deepEqual(top(), [a2, a1]);
    assert.match($$(".votes-top-item")[1].textContent, /2 points/);
    assert.ok(card(a1).classList.contains("picked"));
    card(a2).querySelector(".votes-card-pick").click();
    assert.deepEqual(top(), [a1], "un clic sur un album classé le retire");
    card(a3).querySelector(".votes-card-pick").click();
    $('.votes-top-item[data-album-id="' + a3 + '"] .votes-top-entry').click();
    assert.deepEqual(top(), [a1], "un clic dans le top le retire aussi");
    assert.equal($(".votes-head h1"), heading, "le titre n'est pas redessiné");
    assert.equal($(".votes-grid"), grid);
    assert.equal(card(a1), firstCard, "les cartes restent en place");
    assert.equal($(".votes-results"), results);
    console.log("OK ajout et retrait sans redessiner la page");

    // (b) Top incomplet : refus côté page, aucun appel réseau.
    const before = posts.length;
    $(".votes-validate").click();
    await delay(50);
    assert.equal(message(), "Il manque 2 albums pour compléter votre top 3");
    assert.equal(posts.length, before, "aucun appel réseau");
    card(a2).querySelector(".votes-card-pick").click();
    $(".votes-validate").click();
    await delay(50);
    assert.equal(message(), "Il manque 1 album pour compléter votre top 3");
    assert.equal(posts.length, before);
    card(a3).querySelector(".votes-card-pick").click();
    card(EXTRA).querySelector(".votes-card-pick").click();
    assert.equal(message(), "Votre top 3 est complet : retirez un album pour en choisir un autre.", "au-delà de N");
    assert.deepEqual(top(), [a1, a2, a3]);
    console.log("OK top incomplet refusé sans réseau, top complet");

    // (c) Validation complète : albumIds dans l'ordre.
    $(".votes-validate").click();
    await until(() => /enregistré/.test(message()), "vote enregistré");
    assert.equal(message(), "Vote enregistré. Vous pouvez le modifier jusqu’à la clôture.");
    const sent = posts.filter(call => call.url === "/api/votes/ballot");
    assert.equal(sent.length, 1);
    assert.deepEqual(sent[0].body, {campaignId: current.id, albumIds: [a1, a2, a3]});
    assert.deepEqual([...VotesUI.draft(current.id)], [], "le brouillon est vidé après le vote");
    console.log("OK validation dans l'ordre");

    // (d) Un vote enregistré ailleurs pré-remplit le top, même avec un brouillon local.
    extraAlbum = false;
    await bob.post("/api/votes/ballot", {campaignId: current.id, albumIds: [a3, a2, a1]});
    VotesUI.addToDraft(current.id, a1, 3);
    await navigate("#/versions", () => !$(".votes-grid"));
    await navigate("#/votes", () => top().length === 3);
    assert.deepEqual(top(), [a3, a2, a1]);
    console.log("OK vote enregistré pré-rempli");

    // (h) Éditions : 20 par page, puis la suite au bouton.
    await until(() => $(".votes-editions select") && $$(".votes-editions option").length > 1, "éditions");
    const editionCount = () => $$(".votes-editions option[value]").filter(option => option.value).length;
    assert.equal(editionCount(), 20);
    const more = $(".votes-editions-more");
    assert.equal(more.hidden, false);
    more.click();
    await until(() => editionCount() === 22, "page suivante des éditions");
    assert.equal(more.hidden, true);
    assert.equal($(".votes-editions select").value, String(current.id), "l'édition affichée est choisie");
    const select = $(".votes-editions select");
    select.value = String(past.id);
    select.dispatchEvent(new window.Event("change"));
    await until(() => window.location.hash === "#/votes/" + past.id && $(".votes-standing"), "édition passée");
    console.log("OK éditions paginées");

    // (f) Campagne close : barres, points, détail par rang.
    assert.equal($(".votes-head h1").textContent, "Top 2025");
    assert.equal($(".votes-grid"), null, "plus de vote après la clôture");
    assert.equal($(".votes-validate"), null);
    const rows = $$(".votes-standing");
    assert.equal(rows.length, 3);
    assert.match(rows[0].textContent, /Arrival/);
    assert.match(rows[0].textContent, /6 points/);
    assert.equal(rows[0].querySelector(".votes-bar-fill").style.width, "100%");
    assert.equal(rows[1].querySelector(".votes-bar-fill").style.width, "50%");
    assert.match($(".votes-voters").textContent, /2 votants/);
    const details = rows[0].querySelector(".votes-standing-details");
    assert.equal(details.hidden, true);
    rows[0].querySelector(".votes-standing-toggle").click();
    assert.equal(details.hidden, false);
    assert.match(details.textContent, /n°1 : 2 votes/);
    assert.match(details.textContent, /n°2 : 0 vote/);
    assert.equal($$(".votes-standing")[0], rows[0], "le dépliage ne redessine pas le classement");
    console.log("OK résultats : barres, points, détail");

    // Erreur du serveur avec paramètres, et l'écran admin absent ne casse pas la page.
    assert.equal(window.eval('App.errorText(new ApiError(400, "votes.not_enough_albums", {count: 5}))'),
      "Il faut au moins 5 albums en lice");
    // Un compte non admin n'a ni lien ni accès.
    assert.equal($(".votes-admin-link"), null, "pas de lien Administrer pour un non-admin");
    await navigate("#/votes/admin", () => $(".votes-admin-forbidden"));
    assert.match($(".votes-admin-forbidden").textContent, /réservé aux administrateurs/);
    await navigate("#/votes/admin/" + current.id, () => $(".votes-admin-forbidden"));
    await navigate("#/votes", () => $(".votes-head h1") && $(".votes-head h1").textContent === "Top <b>x</b>");
    await alice.post("/api/votes/admin/close", {id: current.id});
    $(".votes-validate").click();
    await until(() => /pas ouvert/.test(message()), "vote refusé après la clôture");
    assert.deepEqual(errors, []);
    console.log("OK erreurs du serveur");

    // ---- Longue liste : 120 albums importés par le style « Vote longue liste » (faux Subsonic du serveur de test) ----
    const VOTE_GENRE = "Vote longue liste";
    const long = await alice.post("/api/votes/admin/create", {title: "Longue liste", year: 2026, topSize: 3,
      opensOn: day(-1), closesOn: day(30), resultsVisibility: "live"});
    const importAll = () => alice.post("/api/votes/admin/add-found", {id: long.id, genre: VOTE_GENRE, all: true, exclude: []});
    assert.equal((await importAll()).added, 120);
    const byTitle = new Map();
    for (const offset of [0, 48, 96]) {
      const page = await (await alice.request("/api/votes/albums?campaign=" + long.id + "&offset=" + offset)).json();
      page.albums.forEach(album => byTitle.set(album.title, album.id));
    }
    assert.equal(byTitle.size, 120);
    const zephyr = byTitle.get("Matin d'aurore"), g070 = byTitle.get("Album 070"), first = byTitle.get("Premier jour");
    const cards = () => $$(".votes-grid .votes-card");
    const count = () => $(".votes-count").textContent;

    // Administration : la liste des albums de la campagne est paginée, « Retirer » ne touche qu'à sa ligne.
    actor = alice;
    window.eval("App.user = Object.assign({}, App.user, {isAdmin: true})");
    await navigate("#/votes/admin/" + long.id, () => $$(".votes-admin-album").length === 48);
    assert.equal($(".votes-admin-album-count").textContent, "120 albums");
    const adminMore = $(".votes-admin-albums-more");
    assert.equal(adminMore.hidden, false);
    const firstRow = $(".votes-admin-album");
    adminMore.click();
    await until(() => $$(".votes-admin-album").length === 96, "albums admin : page 2");
    adminMore.click();
    await until(() => $$(".votes-admin-album").length === 120, "albums admin : page 3");
    assert.equal(adminMore.hidden, true);
    assert.equal($(".votes-admin-album"), firstRow, "les pages suivantes s'ajoutent sous les premières");
    $('.votes-admin-album[data-album-id="' + g070 + '"] button').click();
    await until(() => $(".votes-admin-album-count").textContent === "119 albums", "compte après retrait");
    assert.equal($$(".votes-admin-album").length, 119);
    assert.equal($('.votes-admin-album[data-album-id="' + g070 + '"]'), null);
    assert.equal($(".votes-admin-album"), firstRow);
    // L'admin relance l'ajout : seul l'album manquant revient (nouvel identifiant).
    assert.equal((await importAll()).added, 1);
    await alice.post("/api/votes/admin/open", {id: long.id});
    const g070bis = (await (await alice.request("/api/votes/albums?campaign=" + long.id + "&offset=0&q=Album%20070")).json()).albums[0].id;
    actor = bob;
    window.eval("App.user = Object.assign({}, App.user, {isAdmin: false})");
    console.log("OK liste d'administration paginée, retrait");

    // Brouillon (« + » de l'accueil) avec des albums hors de la première page : fiches lues par identifiants.
    assert.equal(VotesUI.addToDraft(long.id, zephyr, 3), true);
    assert.equal(VotesUI.addToDraft(long.id, g070bis, 3), true);
    gets.length = 0;
    await navigate("#/votes", () => cards().length === 48 && top().length === 2);
    assert.equal($(".votes-head h1").textContent, "Longue liste");
    assert.equal(count(), "120 albums");
    assert.deepEqual(top(), [zephyr, g070bis]);
    const byIds = gets.filter(url => /^\/api\/votes\/albums\?.*ids=/.test(url));
    assert.equal(byIds.length, 1, "une seule lecture par identifiants");
    assert.deepEqual(new URL(byIds[0], base).searchParams.get("ids").split(",").map(Number).sort(), [zephyr, g070bis].sort());
    const topZephyr = $('.votes-top-item[data-album-id="' + zephyr + '"]');
    assert.match(topZephyr.textContent, /Matin d'aurore/);
    assert.match(topZephyr.textContent, /3 points/);
    assert.equal(topZephyr.querySelector("img").getAttribute("src"),
      "/api/votes/cover?campaign=" + long.id + "&album=" + zephyr + "&v=vl003");
    assert.equal(card(zephyr), null, "l'album classé n'est pas dans la page chargée");
    assert.equal(card(byTitle.get("<b>gras</b>")).querySelector(".album-name").textContent, "<b>gras</b>");
    assert.equal($(".votes-grid b"), null, "titre en texte");
    console.log("OK brouillon hors page résolu par identifiants, 120 albums annoncés");

    // Top incomplet : aucun appel réseau.
    const sentBefore = posts.length;
    $(".votes-validate").click();
    await delay(50);
    assert.equal(message(), "Il manque 1 album pour compléter votre top 3");
    assert.equal(posts.length, sentBefore);

    // « Afficher plus » ajoute la suite sans effacer le top ni revenir en haut de la page.
    let scrolled = 0;
    window.scrollTo = () => { scrolled += 1; };
    const longFirstCard = cards()[0], topList = $(".votes-top-list"), longGrid = $(".votes-grid");
    $(".votes-more").click();
    await until(() => cards().length === 96, "page 2 de la grille");
    $(".votes-more").click();
    await until(() => cards().length === 120, "page 3 de la grille");
    assert.equal($(".votes-more").hidden, true, "plus rien à charger");
    assert.equal(cards()[0], longFirstCard);
    assert.equal($(".votes-grid"), longGrid);
    assert.equal($(".votes-top-list"), topList);
    assert.deepEqual(top(), [zephyr, g070bis]);
    assert.equal(scrolled, 0, "le défilement n'est pas remis à zéro");
    assert.equal(card(zephyr).querySelector(".votes-card-rank").textContent, "n°1", "le rang apparaît sur une carte arrivée ensuite");
    assert.ok(card(g070bis).classList.contains("picked"));
    console.log("OK Afficher plus : 48 puis la suite, top et défilement gardés");

    // Recherche titre/artiste, sans accent ; seule la grille change.
    const searchBox = $(".votes-search-input");
    const type = text => { searchBox.value = text; searchBox.dispatchEvent(new window.Event("input", {bubbles: true})); };
    const longHeading = $(".votes-head h1");
    type("aurore");
    await until(() => cards().length === 3 && count() === "3 résultats", "recherche aurore");
    assert.deepEqual(cards().map(node => Number(node.dataset.albumId)), [first, byTitle.get("Second souffle"), zephyr]);
    assert.equal($(".votes-more").hidden, true);
    assert.equal(card(zephyr).querySelector(".votes-card-rank").textContent, "n°1");
    type("ETE");
    await until(() => cards().length === 1 && count() === "1 résultat", "recherche sans accent");
    assert.equal(cards()[0].querySelector(".album-name").textContent, "Été indien");
    assert.equal($(".votes-head h1"), longHeading, "la page n'est pas redessinée");
    assert.equal($(".votes-top-list"), topList);
    // Deux recherches rapides : la première répond en dernier et n'écrase pas la seconde.
    slowQuery = "aurore";
    type("aurore");
    await delay(400);
    type("groupe 01");
    await until(() => cards().length === 10 && count() === "10 résultats", "recherche récente");
    await delay(800);
    assert.equal(cards().length, 10, "la réponse périmée est ignorée");
    assert.equal(count(), "10 résultats");
    slowQuery = null;
    type("");
    await until(() => cards().length === 48 && count() === "120 albums", "recherche effacée");
    assert.equal($(".votes-more").hidden, false);
    console.log("OK recherche, accents, réponse périmée ignorée");

    // Vote complet ; après rechargement, le top vient du vote enregistré (sans lecture par identifiants).
    card(first).querySelector(".votes-card-pick").click();
    assert.deepEqual(top(), [zephyr, g070bis, first]);
    $(".votes-validate").click();
    await until(() => /enregistré/.test(message()), "vote de la longue liste");
    assert.deepEqual(posts[posts.length - 1].body, {campaignId: long.id, albumIds: [zephyr, g070bis, first]});
    await navigate("#/versions", () => !$(".votes-grid"));
    gets.length = 0;
    await navigate("#/votes", () => cards().length === 48 && top().length === 3);
    assert.deepEqual(top(), [zephyr, g070bis, first]);
    assert.match($('.votes-top-item[data-album-id="' + zephyr + '"]').textContent, /3 points/);
    assert.equal(gets.filter(url => /ids=/.test(url)).length, 0, "les fiches du vote viennent de la vue de campagne");
    console.log("OK album classé hors page gardé dans le top");

    // Classement visible pendant le vote : 20 lignes, puis la suite au bouton.
    const standingRows = () => $$(".votes-standing");
    await until(() => standingRows().length === 20, "classement : 20 premiers");
    const leader = standingRows()[0];
    assert.match(leader.textContent, /Matin d'aurore/);
    assert.match(leader.textContent, /3 points/);
    assert.equal($(".votes-results-more").hidden, false);
    $(".votes-results-more").click();
    await until(() => standingRows().length === 40, "classement : 20 suivants");
    assert.equal(standingRows()[0], leader, "la suite s'ajoute sous les premières lignes");
    assert.equal(standingRows()[20].querySelector(".votes-standing-rank").textContent, "n°21");
    leader.querySelector(".votes-standing-toggle").click();
    assert.equal(leader.querySelector(".votes-standing-details").hidden, false);
    for (const expected of [60, 80, 100, 120]) {
      $(".votes-results-more").click();
      await until(() => standingRows().length === expected, "classement : " + expected + " lignes");
    }
    assert.equal($(".votes-results-more").hidden, true);
    await alice.post("/api/votes/admin/close", {id: long.id});
    assert.deepEqual(errors, []);
    console.log("OK classement paginé");

    // ---- Administration ----
    const other = await campaign(alice, "Autre campagne", 2026, [], false);
    const limits = (await (await alice.request("/api/votes/campaign")).json()).limits;
    actor = alice;
    window.eval("App.user = Object.assign({}, App.user, {isAdmin: true})");
    await navigate("#/versions", () => !$(".votes-head"));
    await navigate("#/votes", () => $(".votes-admin-link"));
    $(".votes-admin-link").click();
    await until(() => window.location.hash === "#/votes/admin" && $$(".votes-admin-row").length, "liste admin");
    assert.match($(".votes-admin-row").textContent, /Autre campagne/);
    assert.match($(".votes-admin-row .votes-admin-state").textContent, /Ouverte/);
    assert.ok($(".votes-admin-new"), "bouton Nouvelle campagne");
    console.log("OK liste d'administration");

    $(".votes-admin-new").click();
    await until(() => $(".votes-admin-form"), "formulaire de création");
    // Une campagne est ouverte (« Autre campagne ») : le formulaire neuf n'en reprend rien.
    assert.equal($(".votes-admin h1").textContent, "Nouvelle campagne");
    assert.equal($(".votes-admin-title").value, "");
    assert.equal($(".votes-admin-opens").value, "");
    assert.equal($(".votes-admin-closes").value, "");
    assert.equal($(".votes-admin-year").value, String(new Date().getFullYear()));
    assert.equal($(".votes-admin-top-size").value, String(limits.defaultTopSize));
    assert.equal($(".votes-admin-visibility").value, limits.defaultVisibility);
    assert.equal($(".votes-admin-state").textContent, "");
    for (const name of ["open", "close", "reopen"]) assert.equal($(".votes-admin-" + name).hidden, true, name + " caché");
    assert.equal($(".votes-admin-save").hidden, false);
    assert.equal($(".votes-admin-top-size").disabled, false);
    const sizes = $$(".votes-admin-top-size option").map(option => Number(option.value));
    assert.deepEqual(sizes, limits.topSizes, "tailles du top envoyées par le serveur");
    assert.deepEqual($$(".votes-admin-visibility option").map(option => option.value), limits.visibilities);
    assert.equal($(".votes-admin-albums"), null, "albums après la première sauvegarde");
    const fill = (selector, value) => { $(selector).value = value; };
    fill(".votes-admin-title", "Top 2027"); fill(".votes-admin-year", "2027"); fill(".votes-admin-top-size", "3");
    fill(".votes-admin-opens", day(-1)); fill(".votes-admin-closes", day(20)); fill(".votes-admin-visibility", "on_close");
    posts.length = 0;
    $(".votes-admin-save").click();
    await until(() => /^#\/votes\/admin\/\d+$/.test(window.location.hash) && $(".votes-admin-albums"), "campagne créée");
    const created = Number(window.location.hash.split("/").pop());
    assert.deepEqual(posts[0].body, {title: "Top 2027", year: 2027, topSize: 3, opensOn: day(-1), closesOn: day(20),
      resultsVisibility: "on_close"}, "champs envoyés tels quels");
    assert.equal(posts[0].url, "/api/votes/admin/create");
    assert.equal($(".votes-admin-title").value, "Top 2027");
    assert.match($(".votes-admin-state").textContent, /Brouillon/);
    console.log("OK création");

    // Albums : recherche, ajout sans doublon, retrait.
    const formNode = $(".votes-admin-form");
    const search = async term => {
      $(".votes-admin-search-input").value = term;
      $(".votes-admin-search-button").click();
      await until(() => $$(".votes-admin-result").length && $(".votes-admin-results").textContent.includes(term), "résultats " + term);
    };
    const albumRows = () => $$(".votes-admin-album");
    await search("Arrival");
    $(".votes-admin-result button").click();
    await until(() => albumRows().length === 1, "album ajouté");
    assert.match(albumRows()[0].textContent, /Arrival/);
    assert.match(albumRows()[0].querySelector("img").getAttribute("src"), /&v=al1$/, "même adresse de pochette dans l'admin");
    $(".votes-admin-result button").click();
    await delay(300);
    assert.equal(albumRows().length, 1, "pas de doublon");
    // Album déjà retiré ailleurs (autre onglet) : le serveur ne retire rien, la page le dit et relit la liste.
    const arrival = Number(albumRows()[0].dataset.albumId);
    const waterloo = (await alice.post("/api/votes/admin/album/add", {id: created, subsonicAlbumId: "al2"})).id;
    assert.deepEqual(await alice.post("/api/votes/admin/album/remove", {id: created, albumId: arrival}), {removed: true});
    albumRows()[0].querySelector("button").click();
    await until(() => /n’était plus en lice/.test($(".votes-admin-message").textContent), "retrait sans effet signalé");
    await until(() => albumRows().length === 1 && Number(albumRows()[0].dataset.albumId) === waterloo, "liste relue");
    posts.length = 0;
    albumRows()[0].querySelector("button").click();
    await until(() => albumRows().length === 0, "album retiré");
    assert.equal(posts[0].url, "/api/votes/admin/album/remove");
    assert.equal(posts[0].body.id, created);
    for (const [index, term] of ["Arrival", "Waterloo", "Post"].entries()) {
      await search(term);
      $(".votes-admin-result button").click();
      await until(() => albumRows().length === index + 1, "ajout " + term);
    }
    assert.equal($(".votes-admin-form"), formNode, "le formulaire n'est pas redessiné");
    assert.equal($(".votes-admin-title").value, "Top 2027");
    console.log("OK albums : ajout, doublon, retrait");

    // Ouvrir : l'erreur du serveur s'affiche à côté du bouton.
    $(".votes-admin-open").click();
    await until(() => /déjà ouverte/.test($(".votes-admin-message").textContent), "refus campagne déjà ouverte");
    assert.match($(".votes-admin-message").textContent, /Autre campagne/);
    await alice.post("/api/votes/admin/close", {id: other.id});
    $(".votes-admin-open").click();
    await until(() => /Ouverte/.test($(".votes-admin-state").textContent), "campagne ouverte");
    assert.equal($(".votes-admin-open").hidden, true);
    assert.equal($(".votes-admin-close").hidden, false);
    assert.equal($(".votes-admin-top-size").disabled, false, "taille libre tant qu'aucun vote");
    assert.equal($(".votes-admin-form"), formNode);
    console.log("OK ouverture refusée puis acceptée");

    // Retrait sous le top refusé par le serveur.
    albumRows()[0].querySelector("button").click();
    await until(() => /au moins 3 albums/.test($(".votes-admin-message").textContent), "retrait refusé");
    assert.equal(albumRows().length, 3);

    // Après un vote : taille du top verrouillée ; clôture puis réouverture.
    const ids = albumRows().map(row => Number(row.dataset.albumId));
    await bob.post("/api/votes/ballot", {campaignId: created, albumIds: ids});
    $(".votes-admin-title").value = "Top 2027 bis";
    posts.length = 0;
    $(".votes-admin-save").click();
    await until(() => /Enregistré/.test($(".votes-admin-message").textContent), "enregistré");
    assert.equal(posts[0].url, "/api/votes/admin/update");
    assert.equal(posts[0].body.id, created);
    assert.equal(posts[0].body.title, "Top 2027 bis");
    assert.equal($(".votes-admin-top-size").disabled, true, "taille verrouillée après un vote");
    $(".votes-admin-close").click();
    await until(() => /Clôturée/.test($(".votes-admin-state").textContent), "clôturée");
    assert.equal($(".votes-admin-reopen").hidden, false);
    posts.length = 0;
    $(".votes-admin-reopen").click();
    await until(() => /Ouverte/.test($(".votes-admin-state").textContent), "rouverte");
    assert.deepEqual(posts[0].body, {id: created, closesOn: day(20)});
    assert.equal($(".votes-admin-top-size").disabled, true);
    assert.equal($(".votes-admin-form"), formNode);
    console.log("OK verrou de la taille, clôture, réouverture");
    assert.deepEqual(errors, []);
  } finally {
    window.close();
    agent.destroy();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
