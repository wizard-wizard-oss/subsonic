// Une fenêtre étroite avec une souris conserve le nouveau web ; le tactile garde son adaptateur existant.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {JSDOM} = require(process.argv[2] || "jsdom");
const root=path.join(__dirname,"../src/web-pc");
function check(width,touch,expected){
  const dom=new JSDOM(fs.readFileSync(path.join(root,"index.html"),"utf8"),{url:"https://music.example/",runScripts:"outside-only"});
  const w=dom.window,d=w.document;
  const run=code=>vm.runInContext(code,dom.getInternalVMContext());
  w.matchMedia=query=>({matches:query.split(",").some(branch=>branch.split(/\s+and\s+/).every(condition=>{
    const limit=condition.match(/max-width:\s*(\d+)px/);
    if(limit)return width<=Number(limit[1]);
    if(condition.includes("hover: none") || condition.includes("pointer: coarse"))return touch;
    throw new Error("Condition média inconnue : "+condition);
  })),addEventListener(){}});
  for(const file of ["core","icons"])run(fs.readFileSync(path.join(root,"static/js/"+file+".js"),"utf8"));
  run('App.user={id:1,roles:[]};App.preferences={};App.music={route:null};class MobileNavigation{destroy(){}}');
  d.getElementById("app").hidden=false;
  for(const file of ["desktop-playlists","desktop-navigation","mobile/bootstrap"])run(fs.readFileSync(path.join(root,"static/js/"+file+".js"),"utf8"));
  assert.equal(run("App.layout"),expected,`${width}px, tactile=${touch}`);
  if(expected==="desktop"){
    assert.ok(d.querySelector("#sidebar>.topnav"));
    assert.equal(d.querySelector(".topbar>.topnav"),null);
    assert.equal(d.querySelector("#sidebar a[href='#/news'] span").dataset.t,"nav.webzines");
  }
  w.close();
}
for(const width of [600,809,820,1024,1440])check(width,false,"desktop");
for(const width of [390,809,1024])check(width,true,"mobile");
check(1440,true,"desktop");
console.log("OK fenêtre ordinateur étroite : menu vertical conservé ; tactile isolé");

// Une vidéo masquée ne doit pas réserver la place d’un panneau fermé.
function videoColumnCheck(desktop, sidebar, closedColumns, openColumns) {
  const dom = new JSDOM('<body data-chat="closed" data-video="on" data-video-source="youtube"><div class="app"><main></main></div></body>');
  const w = dom.window, d = w.document, body = d.body, app = d.querySelector(".app");
  for (const file of ["layout", "desktop-layout", "player"]) {
    const style = d.createElement("style");
    style.textContent = fs.readFileSync(path.join(root, "static/css/" + file + ".css"), "utf8");
    d.head.append(style);
  }
  body.dataset.sidebar = sidebar;
  if (desktop) body.dataset.desktopLayout = "true";
  // jsdom expose les variables déclarées ; leur héritage se lit sur le parent.
  const columns = () => desktop
    ? w.getComputedStyle(app).getPropertyValue("--desktop-right-column").trim() ||
      w.getComputedStyle(body).getPropertyValue("--desktop-right-column").trim()
    : w.getComputedStyle(app).gridTemplateColumns;
  const label = desktop ? "ordinateur" : "classique, menu " + sidebar;
  try {
    assert.equal(columns(), closedColumns, label + " : YouTube masqué, salon fermé, aucune colonne vide");
    body.dataset.chat = "open";
    assert.equal(columns(), openColumns, label + " : le salon ouvert garde sa place");
    body.dataset.chat = "closed";
    body.dataset.lyrics = "open";
    assert.equal(columns(), openColumns, label + " : les paroles ouvertes gardent leur place");
    delete body.dataset.lyrics;
    assert.equal(columns(), closedColumns, label + " : fermer les paroles rend la place à la page");
    body.dataset.videoSource = "soundcloud";
    assert.equal(columns(), openColumns, label + " : SoundCloud visible garde sa place");
    body.dataset.videoSource = "youtube";
    assert.equal(columns(), closedColumns, label + " : retour à YouTube sans colonne résiduelle");
  } finally { w.close(); }
}
videoColumnCheck(true, "pinned", "0px", "var(--chat-width)");
videoColumnCheck(false, "pinned", "var(--sidebar-width) minmax(0, 1fr) 0", "var(--sidebar-width) minmax(0, 1fr) var(--chat-width)");
for (const sidebar of ["hover", "hidden"]) {
  videoColumnCheck(false, sidebar, "0 minmax(0, 1fr) 0", "0 minmax(0, 1fr) var(--chat-width)");
}
console.log("OK YouTube masqué : aucune colonne vide ; salon, paroles et SoundCloud restent accessibles");
