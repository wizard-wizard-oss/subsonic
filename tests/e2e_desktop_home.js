// Accueil ordinateur : vrais composants, données personnelles et radar existant simulés.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {JSDOM} = require(process.argv[2] || "jsdom");
const directory = path.join(__dirname, "../src/web-pc");
const dom = new JSDOM('<main></main>', {url:"https://music.example/", runScripts:"outside-only", pretendToBeVisual:true});
const w = dom.window, d = w.document;
const run = source => vm.runInContext(source, dom.getInternalVMContext());
const load = name => run(fs.readFileSync(path.join(directory,"static/js/" + name + ".js"),"utf8"));
const tick = () => new Promise(resolve => setTimeout(resolve,0));
const settle = async () => { for (let i=0;i<8;i++) await tick(); };
const calls = [], writes = [];
const album = (id,name) => ({id,name,artist:"Artist",coverId:"cover",artistId:"artist"});
let releaseRadar;
w.get = async (url,params) => {
  calls.push({url,params});
  if (url === "/api/home") return {newest:[album("new","Newest")],mostPlayed:[],topRated:[],discussed:[]};
  if (url === "/api/acoustic/coverage") return {total:100,initial:20,detailed:10,leaders:[{name:"Manu",tracks:6},{name:"Roberto",tracks:4}]};
  if (url === "/api/home/personal") return {recent:[album("old","Recent")],nextBefore:null};
  if (url === "/api/home/selections" && w.deferSelections) return new Promise(resolve => {w.resolveSelections=resolve;});
  if (url === "/api/home/selections" && w.selectionSeed) return {selections:[
    {kind:"history",seed:w.selectionSeed,albums:[album("similar","Suggested")]}]};
  if (url === "/api/home/selections") return {basis:"history",seed:{artist:"Joy Division"},selectionExclusions:[],
    selections:[
      {kind:"history",seed:{id:"track1",albumId:"closer",artist:"Joy Division",album:"Closer"},albums:[album("similar","Suggested")]},
      {kind:"history",seed:{id:"track2",albumId:"jazzmatazz",artist:"Guru",album:"Jazzmatazz"},albums:[album("rap","Rap selection")]},
      {kind:"style",family:"hiphop",albums:[album("hiphop","Hip-hop selection")],next:{test:"hiphop-next"},artistKeys:["artist-hiphop"]},
      {kind:"style",family:"metal",albums:[album("metal","Metal selection")],next:{test:"metal-next"},artistKeys:["artist-metal"]}]};
  if (url === "/api/home/compilations") {
    w.compilationDraws=(w.compilationDraws||0)+1;
    if (w.noCompilations) return {available:false,folderId:"",albums:[],families:[]};
    return {available:true,folderId:"fcomp",albums:[album("comp"+w.compilationDraws,"Comp "+w.compilationDraws)],families:["rock"]};
  }
  if (url === "/api/home/votes") {
    if (w.votesFail) { w.votesFail = false; throw new Error("votes indisponibles"); }
    return w.votesState || {kind:"none",campaign:null,daysLeft:null,voters:0,candidates:[],winner:null};
  }
  if (url === "/api/news/releases/radar") return new Promise(resolve => {releaseRadar=resolve;});
  if (url === "/api/albums") return {albums:[album("new","Newest"),album("not-shown","Hidden")],hasMore:false};
  if (url === "/api/artist") return {albums:[album("comp-hidden","Other compilation")]};
  if (url === "/api/album") return {id:params.id,coverId:"cover",songs:[{id:"s1",title:"Song"}]};
  throw new Error("Unexpected request " + url);
};
w.post = async (url,body) => {
  writes.push({url,body});
  if (url === "/api/home/mix") return {songs:Array.from({length:30},(_,i)=>({id:body.albumIds[i%body.albumIds.length]+"-"+i,coverId:"cover"}))};
  if (url === "/api/home/selection") {
    const key=body.after.test;
    return {albums:[album(key,"Selection continued")],next:null,albumKeys:["album-"+key],artistKeys:["artist-"+key]};
  }
  return {};
};
try {
  for (const file of ["core","icons","player","views","home-album-source","home-sections","album-rail","home-resume","weekly-releases","weekly-radar","votes-shared","home-votes"]) load(file);
  run(`
    Views.listen={link:(artist,title)=>"#/listen/"+encodeURIComponent(artist)+"/"+encodeURIComponent(title)};
    App.user={id:1,roles:["stream"]}; App.preferences={}; App.texts={
      "home.resume":"Reprendre l’écoute","home.continue":"Reprendre à {position}","home.personal_recent":"Écoutés récemment",
      "home.acoustic_coverage":"{initial} signatures — {detailed} détaillées — {percent} % sur {total}",
      "home.acoustic_leaders":"Top des contributeurs","home.acoustic_leader":"{name} · {tracks}",
      "home.because":"Parce que vous avez écouté {artist}","home.selection_history":"Parce que vous avez écouté {album} — {artist}","home.style_selection":"Du {style} pour vous","home.family_hiphop":"hip-hop","home.family_metal":"metal","home.recommendations":"Recommandations reçues",
      "weekly.title":"Sorties de la semaine","home.newest":"Derniers albums ajoutés","home.see_all":"Tout voir",
      "votes.home.title":"{title}","votes.home.vote":"Voter","votes.home.add":"Ajouter {title} à mon top",
      "votes.home.days_left":"{count} jours restants","votes.home.days_left_one":"Dernier jour","votes.voters":"{count} votants","votes.voters_one":"1 votant",
      "votes.home.voted":"Vote enregistré","votes.home.edit":"Modifier mon vote","votes.home.closed":"Vote clos : le n°1 de {title} est {album}, de {artist}",
      "votes.home.results":"Voir le classement","home.retry":"Réessayer",
      "home.random_play":"Écouter au hasard : {title}","home.compilations":"Compilations au hasard","home.other_compilations":"D’autres compilations"};
    App.api.get=window.get;App.api.post=window.post;App.live={on(){return ()=>{};}};
    App.player={current:{id:"s1",title:"Song",artist:"Daft Punk",coverId:"c"},position:42,playing:false,toggle(){this.playing=!this.playing;App.bus.emit("player");}};
    Player.shuffled=list=>list.slice().reverse();
    App.player.playbackRevision=0;App.player.requestPlayback=Player.prototype.requestPlayback;window.played=[];window.toasts=[];App.toast=text=>window.toasts.push(text);
    App.player.playList=(songs,start,shuffle)=>{App.player.requestPlayback();window.played.push({songs,start,shuffle});};
    App.music={queueMemory:{ready:Promise.resolve()}};
    App.layout="desktop";
    const ListenLaterUI={load:async()=>({recommendations:window.noAdvice?[]:[{target:{title:"Received"}}]}),
      preview:group=>App.el("article.listen-later-card",{text:group.target.title})};
    Views.albumGrid=albums=>App.el("div.album-grid",{},albums.map(album=>App.el("article.album-card",{},App.el("strong",{text:album.name}))));
  `);
  load("desktop-home");
} catch(error) { console.error(error);w.close();process.exit(1); }
(async () => {
  run('window.route={};DesktopHome.render(document.querySelector("main"),window.route)');
  await settle();
  const invitation=d.querySelector(".acoustic-invitation");
  assert.ok(invitation, "invitation au calcul sur l’accueil");
  assert.equal(d.querySelector(".desktop-home").firstElementChild,invitation);
  assert.ok(invitation.querySelector(".acoustic-invitation-preview svg"), "icône du mix montrée dans le message");
  assert.ok(invitation.querySelectorAll(".acoustic-invitation-content > p").length >= 5,"message aéré en paragraphes");
  assert.equal(invitation.querySelector(".acoustic-invitation-preview svg path").getAttribute("d"),run("ICONS.music"));
  assert.match(invitation.querySelector(".acoustic-coverage").textContent,/20 signatures — 10 détaillées — 30 % sur 100/);
  assert.equal(invitation.querySelector(".acoustic-coverage").closest(".acoustic-invitation-content"),null,
    "l'avancement reste visible lorsque le message est replié");
  assert.ok(invitation.querySelector(".acoustic-leaders").textContent.includes("Manu"));
  assert.ok(invitation.querySelector(".acoustic-leaders").textContent.includes("6"));
  assert.ok(invitation.querySelector(".acoustic-invitation-lead strong"),"consigne simple mise en gras");
  const toggleInvitation=invitation.querySelector(".acoustic-invitation-toggle");
  toggleInvitation.click();
  assert.equal(d.querySelector(".acoustic-invitation"),invitation,"le titre reste visible");
  assert.equal(invitation.querySelector(".acoustic-invitation-content").hidden,true);
  assert.equal(toggleInvitation.getAttribute("aria-expanded"),"false");
  assert.equal(run('Views.acousticInvitation().querySelector(".acoustic-invitation-content").hidden'),false,"déplié à chaque nouvelle visite");
  toggleInvitation.click();
  assert.equal(invitation.querySelector(".acoustic-invitation-content").hidden,false);
  assert.equal(toggleInvitation.getAttribute("aria-expanded"),"true");
  toggleInvitation.click();
  assert.equal(run('App.user={id:2,roles:["stream"]};Views.acousticInvitation().querySelector(".acoustic-invitation-content").hidden'),false,"autre compte non replié");
  run('App.user={id:1,roles:["stream"]}');
  assert.ok(d.querySelector(".desktop-home"));
  assert.equal(d.querySelector(".home-rail-all"),null);
  assert.equal(d.querySelector('.home-newest h2 a').getAttribute("href"),"#/albums/newest");
  assert.equal(d.querySelector(".library-collection"),null);
  assert.ok(d.querySelector(".home-rail").textContent.includes("Recommandations reçues"));
  assert.equal(d.querySelectorAll(".home-suggestions").length,4);
  assert.ok(d.querySelector("main").textContent.includes("Parce que vous avez écouté Closer — Joy Division"));
  assert.ok(d.querySelector("main").textContent.includes("Parce que vous avez écouté Jazzmatazz — Guru"));
  assert.ok(d.querySelector("main").textContent.includes("Du hip-hop pour vous"));
  assert.ok(d.querySelector("main").textContent.includes("Du metal pour vous"));
  assert.ok(d.querySelector("main").textContent.includes("Recent"));
  assert.ok(releaseRadar);
  releaseRadar({monday:"2026-11-23",cards:[{id:"release",title:"Radar album",artist:"Musician",date:"2026-11-27",type:"Album",reasons:[]}],next:48});
  await settle();
  const release = d.querySelector(".home-releases .weekly-card");
  assert.ok(release);
  assert.equal(release.querySelector(".weekly-actions a").getAttribute("href"),"#/listen/Musician/Radar%20album");
  const request = calls.find(c=>c.url==="/api/news/releases/radar");
  assert.equal(request.params.filter,"all");
  assert.equal(request.params.offset,0);
  assert.equal(new Date(request.params.monday+"T00:00:00Z").getUTCDay(),1);
  assert.equal(writes.length,0); // Les aperçus ne marquent pas les conseils comme lus.
  const metalRail=[...d.querySelectorAll('.home-suggestions-style')].find(node=>node.textContent.includes('Du metal pour vous'));
  const originalCard=metalRail.querySelector('.album-card');
  const unchangedHeading=d.querySelector('.home-recent h2');
  const hiphopRail=[...d.querySelectorAll('.home-suggestions-style')].find(node=>node.textContent.includes('Du hip-hop pour vous'));
  metalRail.querySelectorAll('.home-rail-arrow')[1].click();
  hiphopRail.querySelectorAll('.home-rail-arrow')[1].click();await settle();
  assert.equal(metalRail.querySelectorAll('.album-card').length,2,'la fin de rangée charge le lot suivant');
  assert.equal(metalRail.querySelector('.album-card'),originalCard,'les cartes précédentes restent en place');
  assert.equal(d.querySelector('.home-recent h2'),unchangedHeading);
  assert.equal(writes.filter(call=>call.url==='/api/home/selection').length,2);
  assert.ok(writes.at(-1).body.excluded.includes('album-metal-next'),'les rangées partagent les exclusions même après deux clics simultanés');
  assert.deepEqual(JSON.parse(JSON.stringify(writes.at(-2).body.after)),{test:'metal-next'});
  // Compilations au hasard : titre vers le dossier, ↻ ne remplace que cette rangée.
  const compilations=d.querySelector('.home-compilations');
  assert.equal(compilations.hidden,false);
  assert.equal(compilations.querySelector('h2 a').getAttribute('href'),'#/artist/fcomp');
  assert.ok(compilations.textContent.includes('Compilations au hasard'));
  assert.ok(compilations.textContent.includes('Comp 1'));
  const keptHeading=d.querySelector('.home-recent h2');
  compilations.querySelector('.home-compilations-refresh').click();await settle();
  assert.ok(compilations.textContent.includes('Comp 2'));
  assert.equal(compilations.textContent.includes('Comp 1'),false);
  assert.equal(compilations.querySelectorAll('.album-card').length,1);
  assert.equal(d.querySelector('.home-recent h2'),keptHeading,'le reste de la page ne bouge pas');
  // Chaque rangée d'albums a un bouton aléatoire (playlist tirée de ses albums) et un bouton rafraîchir circulaire.
  assert.equal(compilations.querySelector('.home-compilations-refresh svg path').getAttribute('d').startsWith('M20 11'),true,'icône circulaire');
  const randoms=[...d.querySelectorAll('.home-random')];
  assert.equal(randoms.length,7,'récents, quatre sélections, derniers ajoutés et compilations');
  const newestRandom=d.querySelector('.home-newest .home-random');
  assert.ok(newestRandom.getAttribute('aria-label').includes('Derniers albums ajoutés'));
  const albumCalls=calls.length;
  newestRandom.click();await settle();
  assert.equal(w.played.length,1);
  assert.equal(w.toasts.length,1);
  assert.equal(w.played[0].shuffle,undefined,"le lecteur conserve l’alternance calculée par le serveur");
  assert.equal(w.played[0].songs.length,30);
  assert.ok(w.played[0].songs.some(song=>song.id.startsWith('not-shown-')),'le mix inclut des albums non affichés');
  assert.deepEqual(Array.from(writes.at(-1).body.albumIds),['new','not-shown']);
  assert.equal(w.played[0].songs[0].coverId,'cover');
  assert.equal(calls.slice(albumCalls).filter(call=>call.url==='/api/album').length,0);
  assert.equal(d.querySelectorAll('.home-newest .album-card').length,1,'le mix ne charge pas de cartes supplémentaires');
  assert.equal(newestRandom.disabled,false,'le bouton redevient disponible');
  d.querySelector(".personal-resume button").click();
  assert.ok(d.querySelector(".personal-resume button").getAttribute("aria-label").length);

  // Les boutons défilent uniquement leur rangée et chargent la suite à son extrémité.
  run('window.rail=new AlbumRail("Test");document.querySelector("main").append(rail.root);rail.append([App.el("article",{text:"First"})]);');
  const track = w.eval("rail.track");
  Object.defineProperties(track,{clientWidth:{value:500},scrollWidth:{get(){return this.children.length*500;}}});
  track.scrollBy = ({left}) => {track.scrollLeft+=left;track.dispatchEvent(new w.Event("scroll"));};
  run('rail.more(async()=>{rail.append([App.el("article",{text:"Second"})]);rail.more(null);});rail.update();');
  const previous = w.eval("rail.previous"), next = w.eval("rail.next");
  assert.equal(previous.disabled,true);
  next.click();await settle();
  assert.equal(track.children.length,2);
  assert.ok(track.scrollLeft>0);
  assert.equal(previous.disabled,false);
  const heading = d.querySelector(".desktop-home h2");
  const offset = track.scrollLeft;
  assert.equal(heading,d.querySelector(".desktop-home h2"));

  // Un premier lot trop court pour déborder (un seul album) charge la suite sans clic ni défilement.
  run('window.shortRail=new AlbumRail("Short");document.querySelector("main").append(shortRail.root);window.shortLoads=0;' +
    'shortRail.append([App.el("article",{text:"Only"})]);');
  const shortTrack = w.eval("shortRail.track");
  Object.defineProperties(shortTrack,{clientWidth:{value:1000},scrollWidth:{get(){return this.children.length*250;}}});
  run('const fill=async()=>{shortLoads++;shortRail.append([App.el("article"),App.el("article")]);' +
    'shortRail.more(shortLoads<2?fill:null);};shortRail.more(fill);');
  await new Promise(resolve => setTimeout(resolve, 200));
  assert.equal(w.eval("shortLoads"),2,"la rangée courte se complète seule, puis s'arrête quand la suite est épuisée");
  assert.equal(shortTrack.children.length,5);

  // Une réponse du radar d’un ancien compte est ignorée.
  run('DesktopHome.destroy();window.otherRoute={};DesktopHome.render(document.querySelector("main"),otherRoute)');
  await settle();
  run('App.user={id:2,roles:["stream"]};otherRoute.stale=true;DesktopHome.destroy();');
  releaseRadar({cards:[{id:"private",title:"Private album",artist:"Private",date:"2026-11-27",type:"Album",reasons:[]}],next:null});
  await settle();
  assert.equal(d.querySelector("main").textContent.includes("Private album"),false);
  assert.ok(offset>0);

  // Le défilement natif charge la suite sans clic sur les flèches.
  run('window.swipeRail=new AlbumRail("Swipe");document.querySelector("main").append(swipeRail.root);swipeRail.append([App.el("article"),App.el("article")]);');
  const swipe=w.eval("swipeRail.track");
  Object.defineProperties(swipe,{clientWidth:{value:500},scrollWidth:{get(){return this.children.length*500;}}});
  run('swipeRail.more(async()=>{swipeRail.append([App.el("article")]);swipeRail.more(null);})');
  swipe.scrollLeft=500;swipe.dispatchEvent(new w.Event("scroll"));await settle();
  assert.equal(swipe.children.length,3);

  run('DesktopHome.destroy();window.noAdvice=true;DesktopHome.render(document.querySelector("main"),{});');
  await settle();
  assert.equal(d.querySelector('.home-received').hidden,true);
  run('window.noAdvice=false;');

  // Sans dossier des compilations, la rangée reste cachée.
  run('DesktopHome.destroy();window.noCompilations=true;DesktopHome.render(document.querySelector("main"),{});');
  await settle();
  assert.equal(d.querySelector('.home-compilations').hidden,true);
  run('window.noCompilations=false;');

  // Détruire la page suffit à ignorer ses réponses, même si son nœud est encore attaché.
  run('App.user={id:1,roles:["stream"]};DesktopHome.render(document.querySelector("main"),{});');
  await settle();
  run('DesktopHome.destroy()');
  releaseRadar({cards:[{id:"late",title:"Late album",artist:"Late",date:"2026-11-27",type:"Album",reasons:[]}],next:null});
  await settle();
  assert.equal(d.querySelector("main").textContent.includes("Late album"),false);

  // « Écoutés récemment » s'affiche sans attendre les sélections, qui viennent ensuite juste en dessous.
  run('DesktopHome.destroy();window.deferSelections=true;App.user={id:1,roles:["stream"]};DesktopHome.render(document.querySelector("main"),{});');
  await settle();
  assert.ok(d.querySelector('.home-recent').textContent.includes("Recent"),'la rangée récente n’attend pas les sélections');
  assert.equal(d.querySelectorAll('.home-suggestions').length,0);
  const recentHeading=d.querySelector('.home-recent h2');
  w.resolveSelections({basis:"history",selectionExclusions:["album-late"],selections:[
    {kind:"history",seed:{album:"Closer",artist:"Joy Division"},albums:[album("late","Late selection")]},
    {kind:"style",family:"metal",albums:[album("late-metal","Late metal")],next:{test:"late-next"}}]});
  await settle();
  const rows=[...d.querySelectorAll('.desktop-home > .home-rail')];
  const recentIndex=rows.indexOf(d.querySelector('.home-recent'));
  assert.ok(rows[recentIndex+1].classList.contains('home-suggestions-history'),'les sélections suivent la rangée récente');
  assert.ok(rows[recentIndex+2].classList.contains('home-suggestions-style'));
  assert.equal(d.querySelector('.home-recent h2'),recentHeading,'la rangée récente reste en place');
  rows[recentIndex+2].querySelectorAll('.home-rail-arrow')[1].click();await settle();
  assert.ok(writes.at(-1).body.excluded.includes('album-late'),'les exclusions arrivent avec les sélections');

  // Les sélections personnelles d'un ancien compte n'apparaissent pas après une réponse tardive.
  run('DesktopHome.destroy();App.user={id:1,roles:["stream"]};DesktopHome.render(document.querySelector("main"),{});');
  await settle();
  run('App.user={id:2,roles:["stream"]};');
  w.resolveSelections({selections:[{kind:"history",seed:{album:"Private",artist:"Private"},albums:[album("private","Private choice")]}]});
  await settle();
  assert.equal(d.querySelectorAll('.home-suggestions').length,0);
  run('window.deferSelections=false;');

  // Rangée d'invitation au vote : quatre états, sans retarder le reste de l'accueil.
  const votesCard=(id,title)=>({id,subsonicId:"s"+id,title,artist:"Band "+id,year:2026,hasCover:true});
  const votesOf=extra=>Object.assign({kind:"none",campaign:{id:7,title:"Top 2026",topSize:3},daysLeft:null,voters:0,candidates:[],winner:null},extra);
  const homeVotes=()=>d.querySelectorAll(".home-votes");
  const votesCalls=()=>calls.filter(c=>c.url==="/api/home/votes").length;
  const renderHome=async state=>{
    run("DesktopHome.destroy();App.user={id:1,roles:[\"stream\"]};");
    w.votesState=state;calls.length=0;w.localStorage.clear();w.location.hash="";
    run('DesktopHome.render(document.querySelector("main"),{})');await settle();
  };
  await renderHome(votesOf({kind:"none"}));
  assert.equal(homeVotes().length,0,"kind=none ne crée aucun nœud");
  assert.equal(d.querySelector("main").innerHTML.includes("votes-home"),false);
  assert.equal(votesCalls(),1,"une seule requête /api/home/votes");

  await renderHome(votesOf({kind:"vote",daysLeft:2,voters:5,candidates:[votesCard(11,"Zed <b>x</b>"),votesCard(12,"Alpha"),votesCard(13,"Mid")]}));
  const row=d.querySelector(".home-votes");
  assert.ok(row.classList.contains("home-rail"),"la rangée réutilise AlbumRail");
  assert.equal(d.querySelector(".personal-resume").nextElementSibling,row,"juste sous la reprise, avant les recommandations");
  assert.equal(votesCalls(),1);
  assert.ok(row.textContent.includes("Top 2026") && row.textContent.includes("2 jours restants") && row.textContent.includes("5 votants"));
  const names=[...row.querySelectorAll(".votes-home-title")].map(n=>n.textContent);
  assert.deepEqual(names,["Zed <b>x</b>","Alpha","Mid"],"ordre du serveur conservé, titre en texte");
  assert.equal(row.querySelector("b"),null,"aucun HTML dans les titres");
  assert.equal(row.querySelector(".votes-home-artist").textContent,"Band 11");
  assert.equal(row.querySelector("img.cover").getAttribute("src"),"/api/votes/cover?campaign=7&album=11&v=s11","l’album Subsonic dans l’adresse : pas de vieille pochette en cache");
  assert.equal(row.querySelector("a.votes-home-vote").getAttribute("href"),"#/votes/7");
  assert.equal(row.querySelector("a.votes-home-vote").textContent,"Voter");
  assert.ok(d.querySelector(".home-recent"),"le reste de l'accueil est là");
  row.querySelectorAll(".votes-home-add")[1].click();
  assert.equal(w.location.hash,"#/votes/7");
  assert.deepEqual(JSON.parse(w.localStorage.getItem("pmw.votes.draft.1.7")),[12],"le + ajoute au brouillon du compte");
  row.querySelectorAll(".votes-home-add")[1].click();
  row.querySelectorAll(".votes-home-add")[0].click();
  assert.deepEqual(JSON.parse(w.localStorage.getItem("pmw.votes.draft.1.7")),[12,11],"sans doublon, dans l'ordre");

  // Top déjà complet : le + n'ajoute rien mais mène à la page de vote, qui le dira une fois.
  await renderHome(votesOf({kind:"vote",daysLeft:2,voters:5,candidates:[11,12,13,14].map(id=>votesCard(id,"T"+id))}));
  w.localStorage.setItem("pmw.votes.draft.1.7",JSON.stringify([11,12,13]));
  d.querySelectorAll(".home-votes .votes-home-add")[3].click();
  assert.equal(w.location.hash,"#/votes/7","le + mène quand même à la page de vote");
  assert.deepEqual(JSON.parse(w.localStorage.getItem("pmw.votes.draft.1.7")),[11,12,13],"top complet : rien n'est ajouté");
  assert.equal(run("VotesUI.takeFullNotice(7)"),true,"la page de vote saura que le top était complet");
  assert.equal(run("VotesUI.takeFullNotice(7)"),false,"une seule fois");

  await renderHome(votesOf({kind:"vote",daysLeft:1,voters:1,candidates:[votesCard(11,"Solo")]}));
  assert.ok(d.querySelector(".home-votes").textContent.includes("Dernier jour"));
  assert.ok(d.querySelector(".home-votes").textContent.includes("1 votant"));

  await renderHome(votesOf({kind:"voted",daysLeft:3,voters:4}));
  const voted=d.querySelector(".home-votes");
  assert.equal(voted.classList.contains("home-rail"),false,"un simple encadré");
  assert.ok(voted.textContent.includes("Vote enregistré") && voted.textContent.includes("4 votants") && voted.textContent.includes("3 jours restants"));
  assert.equal(voted.querySelector("a").getAttribute("href"),"#/votes/7");
  assert.equal(voted.querySelector("a").textContent,"Modifier mon vote");

  await renderHome(votesOf({kind:"closed",voters:9,winner:votesCard(21,"Champion <i>1</i>")}));
  const closed=d.querySelector(".home-votes");
  assert.ok(closed.textContent.includes("Champion <i>1</i>") && closed.textContent.includes("Band 21"));
  assert.equal(closed.querySelector("i"),null);
  assert.equal(closed.querySelector("img"),null,"texte seulement");
  assert.equal(closed.querySelector("a").getAttribute("href"),"#/votes/7");
  assert.equal(closed.querySelector("a").textContent,"Voir le classement");

  // Une erreur ne touche que cette rangée ; « Réessayer » relance la requête.
  await renderHome(votesOf({kind:"voted",daysLeft:3,voters:4}));
  w.votesFail=true;
  run('DesktopHome.destroy();DesktopHome.render(document.querySelector("main"),{})');await settle();
  assert.equal(homeVotes().length,1);
  assert.ok(d.querySelector(".home-recent").textContent.includes("Recent"),"les autres rangées restent");
  const recentKept=d.querySelector(".home-recent h2");
  const retry=homeVotes()[0].querySelector("button.link-button");
  assert.equal(retry.textContent,"Réessayer");
  retry.click();await settle();
  assert.equal(homeVotes().length,1);
  assert.ok(homeVotes()[0].textContent.includes("Modifier mon vote"));
  assert.equal(d.querySelector(".home-recent h2"),recentKept);

  // Un compte qui change avant la réponse n'affiche rien.
  w.votesState=votesOf({kind:"voted",daysLeft:3,voters:4});
  run('DesktopHome.destroy();App.user={id:1,roles:["stream"]};DesktopHome.render(document.querySelector("main"),{});App.user={id:2,roles:["stream"]};');
  await settle();
  assert.equal(homeVotes().length,0);
  run('App.user={id:1,roles:["stream"]};');
  w.votesState=null;

  // Le serveur regroupe deux pistes du même album : la section garde son repli.
  w.selectionSeed={id:"track1",title:"Isolation",artist:"Joy Division",albumId:"closer",album:"Closer",genre:"Rock"};
  run('DesktopHome.destroy();DesktopHome.render(document.querySelector("main"),{})'); await settle();
  d.querySelector('.home-suggestions-history .home-section-toggle').click();
  assert.equal(d.querySelector('.home-suggestions-history .home-section-toggle').getAttribute('aria-expanded'),'false');
  w.selectionSeed={...w.selectionSeed,id:"closer",title:"",genre:"Post-punk"};
  run('DesktopHome.destroy();DesktopHome.render(document.querySelector("main"),{})'); await settle();
  assert.equal(d.querySelector('.home-suggestions-history .home-section-toggle').getAttribute('aria-expanded'),'false',
    'deux pistes du même album conservent la même préférence');

  // La restauration de file ne réveille pas un point de reprise déjà détruit.
  run('App.music.queueMemory.ready=new Promise(resolve=>window.restoreQueue=resolve);window.oldResume=new HomeResume({});oldResume.destroy();restoreQueue();');
  await settle();
  assert.equal(w.eval('oldResume.root.hidden'),true);
  w.close();console.log("OK accueil ordinateur : rangées, radar réutilisé, reprise, pagination et isolation des comptes");
})().catch(error=>{console.error(error);w.close();process.exitCode=1;});
