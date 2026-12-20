const assert = require("node:assert/strict");
const fs = require("node:fs");
const {JSDOM} = require(process.argv[2] || "jsdom");
const dom = new JSDOM('<main></main><div id="toasts"></div>',{runScripts:"outside-only",url:"https://music.example/"});
const w=dom.window;
w.eval(fs.readFileSync("src/web-pc/static/js/core.js","utf8")+"\nwindow.App=App;");
w.eval(fs.readFileSync("src/web-pc/static/js/acoustic-mix.js","utf8")+"\nwindow.MixTest=AcousticMix;");
let sent, played, transitions;
w.App.api.get=async(path)=>path.endsWith("options") ? {weights:{genre:1,texture:1,construction:1},maximum:5,presets:["transgenre","progressive_tempo","ascending_energy"]} :
  {songs:[{id:"s1",title:"Titre",artist:"Artiste"}]};
w.App.api.post=async(path,body)=>{sent=body;return {songs:[{id:"s1"},{id:"s2"}],
  transitions:body.preset ? [{source:"s1",target:"s2",seconds:4}] : undefined};};
w.App.toast=()=>{};
w.App.player={requestPlayback:()=>()=>true,playList:(songs,start,shuffle,plan)=>{played=songs;transitions=plan;}};
const pause=()=>new Promise(resolve=>setTimeout(resolve,0));
(async()=>{
  const panel=w.MixTest.panel({});
  w.document.querySelector("main").append(panel);
  await pause();
  const sliders=panel.querySelectorAll("input[type=range]");
  assert.equal(sliders.length,3);
  panel.querySelector("input[type=search]").value="Titre";
  panel.querySelector("button").click();
  await pause();
  panel.querySelector(".chip").click();
  sliders[0].value="0"; sliders[1].value="2"; sliders[2].value="5";
  panel.querySelector("button.primary").click();
  await pause();
  assert.equal(sent.song,"s1");
  assert.equal(JSON.stringify(sent.weights),'{"genre":0,"texture":2,"construction":5}');
  assert.equal(played.length,2);
  for (const preset of ["transgenre","progressive_tempo","ascending_energy"]) {
    const mode=panel.querySelector('[data-preset="'+preset+'"]');
    assert.ok(mode, "profil "+preset+" proposé");
    mode.click(); await pause();
    assert.equal(sent.preset,preset);
    assert.equal(sent.song,"s1");
    assert.equal(sent.weights,undefined);
    assert.equal(transitions[0].target,"s2");
  }
  let previewed=0,attempts=0;
  const normalPost=w.App.api.post;
  w.analyseMixReference=async(song,active)=>{assert.equal(song,"s1");assert.ok(active());previewed++;return true;};
  w.App.api.post=async(path,body)=>{
    if(path==='/api/acoustic/mix' && body.preset==='ascending_energy' && ++attempts===1) {
      throw Object.assign(new Error('pending'),{code:'acoustic.mix_energy_pending'});
    }
    return normalPost(path,body);
  };
  panel.querySelector('[data-preset="ascending_energy"]').click();await pause();
  assert.equal(previewed,1,'la référence est analysée automatiquement');
  assert.equal(attempts,2,'le mix est relancé après les mesures');
  w.App.api.post=normalPost;
  let release;
  w.App.api.post=(path,body)=>new Promise(resolve=>{release=async()=>resolve(await normalPost(path,body));});
  const pending=w.MixTest.quick({id:"s2"},panel.querySelector("button"));
  const loading=()=>w.document.querySelector(".toast.loading-indicator");
  assert.equal(loading()?.textContent,"mix.building","loader visible dès la demande de mix");
  await pause();
  assert.ok(loading(),"loader conservé en attendant la réponse");
  await release(); await pending;
  assert.equal(loading(),null,"loader retiré quand la liste est reçue");
  assert.equal(sent.song,"s2");
  w.App.api.post=async()=>{throw new Error("network");};
  await w.MixTest.quick({id:"s2"},panel.querySelector("button"));
  assert.equal(loading(),null,"loader retiré sur erreur API");

  let popup;
  w.Dialogs={open:(title,content)=>{popup=content;w.document.body.append(content);},close:()=>popup.remove()};
  const originalGet=w.App.api.get;
  w.App.api.get=path=>new Promise(resolve=>{release=async()=>resolve(await originalGet(path));});
  const choices=w.MixTest.choose({id:"s1",title:"Titre"},panel.querySelector("button"));
  const status=()=>popup.querySelector('[role="status"]');
  assert.ok(status().classList.contains("loading-indicator"),"options : loader immédiat");
  await release();await choices;
  assert.ok(!status().classList.contains("loading-indicator"));
  w.App.api.post=(path,body)=>new Promise(resolve=>{release=async()=>resolve(await normalPost(path,body));});
  popup.querySelector('[data-preset="ascending_energy"]').click();
  assert.ok(status().classList.contains("loading-indicator"));
  await release();await pause();
  assert.ok(!popup.isConnected,"fenêtre fermée à réception du mix");
})().finally(()=>w.close());
