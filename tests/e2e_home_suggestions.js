// Sélection réelle du serveur, transport Subsonic paginé et cartes de la page ordinateur.
const assert = require("node:assert/strict");
const {JSDOM} = require(process.argv[3] || "jsdom");
const base = "http://127.0.0.1:" + process.argv[2];
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

(async () => {
  const login = await fetch(base + "/api/login", {method:"POST",
    headers:{"Content-Type":"application/json", "X-Requested-With":"pmw"},
    body:JSON.stringify({username:"alice", password:"secret"})});
  assert.equal(login.status, 200);
  const cookie = login.headers.get("set-cookie").split(";")[0];
  const older = await fetch(base + "/api/listening/history", {method:"POST",
    headers:{Cookie:cookie, "Content-Type":"application/json", "X-Requested-With":"pmw"},
    body:JSON.stringify({id:"s4", requestId:"b".repeat(32)})});
  assert.equal(older.status, 200);
  const recorded = await fetch(base + "/api/listening/history", {method:"POST",
    headers:{Cookie:cookie, "Content-Type":"application/json", "X-Requested-With":"pmw"},
    body:JSON.stringify({id:"s1", requestId:"a".repeat(32)})});
  assert.equal(recorded.status, 200);
  const errors = [];
  const dom = await JSDOM.fromURL(base + "/", {runScripts:"dangerously", resources:"usable", pretendToBeVisual:true,
    beforeParse(window) {
      window.matchMedia = () => ({matches:false, addEventListener(){}});
      window.CSS = {escape:value => String(value)};
      window.fetch = (url, options = {}) => fetch(new URL(url, base),
        {...options, headers:{...options.headers, Cookie:cookie}});
      window.EventSource = class {addEventListener(){} close(){}};
      window.Element.prototype.scrollIntoView = function(){};
      window.HTMLMediaElement.prototype.play = () => Promise.resolve();
      window.HTMLMediaElement.prototype.pause = function(){};
      window.HTMLMediaElement.prototype.load = function(){};
      window.addEventListener("error", event => errors.push(event.message));
    }});
  try {
    const d = dom.window.document;
    let cards;
    for (let i = 0; i < 400; i++) {
      cards = [...d.querySelectorAll(".home-suggestions-history .album-card")];
      if (d.querySelectorAll(".home-suggestions").length === 4) break;
      await delay(20);
    }
    const rails = [...d.querySelectorAll(".home-suggestions")];
    assert.equal(rails.length, 4, "deux albums de départ et deux grands styles");
    assert.equal(d.querySelectorAll(".home-suggestions-history").length, 2);
    assert.equal(d.querySelectorAll(".home-suggestions-style").length, 2);
    cards = [...rails[0].querySelectorAll(".album-card")];
    const artists = cards.map(card => card.querySelector(".album-artist").textContent);
    assert.ok(artists.filter(artist => /esot/i.test(artist)).length <= 1, "au plus un disque d’Esoteric");
    assert.equal(artists.length, 12, "les pages suivantes complètent les douze propositions");
    assert.equal(new Set(artists).size, artists.length);
    const links = rails.flatMap(rail => [...rail.querySelectorAll(".album-link")].map(link => link.href));
    assert.equal(new Set(links).size, links.length, "aucun album répété entre les quatre rangées");
    for (const rail of rails) {
      assert.equal(rail.querySelectorAll(".album-card").length, 12);
      const names = [...rail.querySelectorAll(".album-artist")].map(node => node.textContent);
      assert.equal(new Set(names).size, names.length);
    }
    const style = rails[2], track = style.querySelector('.home-rail-track');
    const original = style.querySelector('.album-card');
    Object.defineProperties(track,{clientWidth:{value:500},scrollWidth:{get(){return this.children.length*180;}}});
    for (const count of [24,36]) {
      track.scrollLeft=track.scrollWidth;track.dispatchEvent(new dom.window.Event('scroll'));
      for (let i=0;i<400 && style.querySelectorAll('.album-card').length<count;i++) await delay(20);
      assert.equal(style.querySelectorAll('.album-card').length,count,'la rangée poursuit au-delà de vingt albums');
    }
    assert.equal(style.querySelector('.album-card'),original);
    const allLinks = [...d.querySelectorAll('.home-suggestions .album-link')].map(link=>link.href);
    assert.equal(new Set(allLinks).size,allLinks.length);
    const otherTrack=rails[3].querySelector('.home-rail-track');otherTrack.scrollLeft=123;
    const before=[...style.querySelectorAll('.album-link')].map(link=>link.href);
    style.querySelector('.home-selection-refresh').click();
    for (let i=0;i<400 && style.querySelector('.album-card')===original;i++) await delay(20);
    assert.equal(style.querySelectorAll('.album-card').length,12);
    assert.ok([...style.querySelectorAll('.album-link')].every(link=>!before.includes(link.href)));
    assert.equal(otherTrack.scrollLeft,123,'renouveler une sélection préserve les autres rangées');
    assert.ok(d.querySelector(".home-suggestions h2").textContent.includes("ABBA"));
    assert.equal(errors.length, 0, errors.join("\n"));
    console.log("OK suggestions : quatre rangées, douze artistes par rangée, familles distinctes et aucun album répété");
  } finally { dom.window.close(); }
})().then(() => process.exit(0)).catch(error => {console.error(error); process.exit(1);});
