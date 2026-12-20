// La commande de lecture reste près du numéro, même lorsque la colonne des numéros est masquée.
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const {JSDOM}=require(process.argv[2]||"jsdom");
const dom=new JSDOM('<main></main><div id="dialog-root"></div>',{url:"https://music.example/",runScripts:"outside-only"});
const d=dom.window.document,run=code=>vm.runInContext(code,dom.getInternalVMContext());
const load=file=>run(fs.readFileSync(path.join(__dirname,"../src/web-pc/static/js/"+file+".js"),"utf8"));
(async()=>{try{
  for(const file of ["core","icons","song-columns"])load(file);
  run('App.user={id:1,roles:["stream"]};App.preferences={browse_track:true};App.songColumns=["track","duration"];App.player={current:null,playList(songs,i){this.current=songs[i];}};const ListenLaterUI={recommendButton:()=>App.el("button")};');
  load("song-heart"); load("dialogs"); load("acoustic-mix"); load("views");
  const style=d.createElement("style");style.textContent=fs.readFileSync(path.join(__dirname,"../src/web-pc/static/css/views.css"),"utf8");d.head.append(style);
  run('window.table=Views.songTable([{id:"s1",title:"Premier",track:1},{id:"s2",title:"Deuxième",track:2}]);document.querySelector("main").append(table);');
  assert.equal(d.querySelector('td.title .row-play'),null);
  const second=d.querySelectorAll('tr.song')[1];
  assert.equal(second.querySelector('.row-play').parentElement.nextElementSibling.dataset.songColumn,"track");
  assert.equal(dom.window.getComputedStyle(second.querySelector('.row-play')).opacity,"1");
  assert.equal(dom.window.getComputedStyle(second.querySelector(".song-acoustic-mix")).opacity,"1");
  run('App.player.requestPlayback=()=>()=>true; App.api.get=async()=>({presets:["transgenre"]}); ' +
      'App.toast=()=>{}; App.api.post=async(path,body)=>{window.mixRequest=body;return {songs:[{id:"mixed"}]};}');
  second.querySelector(".song-acoustic-mix").click();
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.ok(d.querySelector('[role="dialog"] [data-preset="transgenre"]'));
  d.querySelector('[role="dialog"] input[type=checkbox]').checked=false;
  d.querySelector('[role="dialog"] [data-preset="transgenre"]').click();
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.equal(run("mixRequest.song"),"s2");
  assert.equal(run("mixRequest.preset"),"transgenre");
  assert.equal(run("mixRequest.includeReference"),false);
  assert.equal(d.querySelector('[role="dialog"]'),null);
  run('App.player.current={id:"previous"}; App.api.get=async()=>({presets:["ascending_energy"]}); ' +
      'App.errorText=()=>"Analyse détaillée nécessaire"; App.api.post=async()=>{throw new Error("pending");}');
  second.querySelector(".song-acoustic-mix").click();
  await new Promise(resolve=>setTimeout(resolve,0));
  d.querySelector('[role="dialog"] [data-preset="ascending_energy"]').click();
  await new Promise(resolve=>setTimeout(resolve,0));
  assert.ok(d.querySelector('[role="dialog"]').textContent.includes("Analyse détaillée nécessaire"));
  assert.equal(run("App.player.current.id"),"previous");
  assert.equal(d.querySelector('[role="dialog"] [data-preset="ascending_energy"]').disabled,false);
  run('Dialogs.close()');
  second.querySelector('.row-play').click();
  assert.equal(run('App.player.current.id'),"s2");
  run('App.preferences.browse_track=false;App.bus.emit("preferences",App.preferences)');
  assert.equal(second.querySelector('[data-song-column="track"]').hidden,true);
  assert.equal(second.querySelector('.row-play').parentElement.hidden,false);
  run('table.destroy()');
  run(`var popularSongs=Array.from({length:7},(_,i)=>({id:'popular'+i,title:'Titre '+i}));
    App.api.get=async()=>({songs:popularSongs});
    var popular=App.el('section');document.querySelector('main').append(popular);`);
  await run('Views.artist.loadPopular(popular,"Artiste",{})');
  assert.equal(d.querySelectorAll('section tr.song').length,5);
  assert.ok(d.querySelector('.artist-popular-play'));
  run('App.player.playList=songs=>window.playedPopular=songs');
  d.querySelector('.artist-popular-play').click();
  assert.equal(run('playedPopular.length'),7,'Tout lire inclut les titres au-delà des cinq affichés');
  run('Views.artist.table.destroy()');dom.window.close();console.log("OK pistes : lecture près du numéro et disponible lorsque le numéro est masqué");
}catch(error){console.error(error);dom.window.close();process.exitCode=1;}

})();
