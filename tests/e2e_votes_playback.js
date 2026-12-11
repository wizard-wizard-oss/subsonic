// Lecture des votes : toutes les pages constituent le réservoir, sans toucher au bulletin.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const {JSDOM} = require(process.argv[2] || 'jsdom');
const dom = new JSDOM('<main></main>', {runScripts: 'outside-only', url: 'https://music.example/'});
const run = code => vm.runInContext(code, dom.getInternalVMContext());
const load = name => run(fs.readFileSync('src/web-pc/static/js/' + name + '.js', 'utf8'));
(async () => {
  load('core'); load('icons'); load('player'); load('queue-memory'); load('queue');
  run(`App.user={id:1,roles:['stream','playlist']}; App.toast=()=>{};
    var played=[], calls=[], picked=[], queued=[], dragged=[];
    var Dnd={source:(node,item)=>dragged.push(item)};
    App.player=Object.assign(Object.create(Player.prototype),{queue:[],index:-1,playbackRevision:0,audio:{stop(){},addEventListener(){}},load(index){this.index=index;},add:songs=>queued.push(songs)});
    App.player.playList=function(songs,start,shuffle){
      Player.prototype.playList.call(this,songs,start,shuffle);played.push({songs,shuffle});};
    Player.shuffled=items=>items.slice().reverse();
    App.api.get=async (url,args)=>{calls.push({url,args});
      if(url==='/api/album') return {coverId:'cover',songs:[{id:args.id+'-song'}]};
      if(url==='/api/votes/album-song')return {song:{id:'a'+(args.album-1)+'-song'}};
      return {albums:[{id:args.offset+1,subsonicId:'a'+args.offset,title:'Album',artist:'Artiste'}],
        offset:args.offset,total:2};};`);
  load('views'); load('vote-playback'); load('votes-shared'); load('votes-grid');
  run(`var grid=new VotesGrid({campaignId:17,searchMax:100,catalogue:new Map(),onPick:id=>picked.push(id),isCurrent:()=>true});
    document.querySelector('main').append(VotesUI.randomButton(17,()=>true,4),grid.root);`);
  await new Promise(resolve=>setTimeout(resolve,10));
  const d=dom.window.document;
  assert.ok(d.querySelector('.votes-card.album-card'));
  assert.equal(d.querySelector('.votes-card .album-link').getAttribute('href'),'#/album/a0');
  assert.equal(run('dragged[0].albumId'),'a0');
  assert.ok(d.querySelector('.album-card-play'));
  assert.ok(d.querySelector('.votes-card > .album-card-play.play-big'),'lecture superposée à la pochette');
  assert.equal(d.querySelector('.album-card-play button'),null,'aucun bouton imbriqué');
  d.querySelector('.album-card-play').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('played[0].songs[0].id'),'a0-song');
  assert.equal(run('picked.length'),0);
  d.querySelector('.album-card-queue').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('queued[0][0].id'),'a0-song');
  const candidate=d.querySelector('.votes-card'), link=candidate.querySelector('.album-link');
  candidate.querySelector('.votes-card-pick').click();
  assert.equal(run('picked.length'),1);
  run('grid.update([1])');
  assert.equal(candidate.querySelector('.votes-card-pick').getAttribute('aria-pressed'),'true');
  assert.equal(candidate.querySelector('.album-link'),link,'la sélection garde la carte classique en place');
  run('App.user.roles=[]');
  assert.equal(run('Views.albumCard(VotesUI.libraryAlbum(grid.catalogue.get(1))).querySelectorAll("button").length'),0);
  run('App.user.roles=["stream","playlist"]');
  assert.equal(run('calls.filter(c=>c.url==="/api/votes/album-song").length'),0,
    'aucune préparation de popularité au chargement de la page');
  d.querySelector('.votes-random').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('calls.some(c=>c.url==="/api/votes/albums" && c.args.offset===1)'),true);
  assert.equal(run('played[1].shuffle'),true);
  assert.deepEqual(Array.from(run('played[1].songs.map(song=>song.id).sort()')),['a0-song','a1-song'],
    'la file inclut les candidats des deux pages');
  assert.equal(run('picked.length'),1);
  assert.equal(d.querySelector('.votes-random').disabled,false);
  run(`var beforeFailure=App.api.get;var lastToast;App.toast=text=>lastToast=text;
    App.api.get=(url,args)=>url==='/api/votes/album-song'
      ? Promise.reject(new ApiError(503,'subsonic.unreachable')) : beforeFailure(url,args);`);
  d.querySelector('.votes-random').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('played.length'),2,'un album Subsonic inaccessible ne remplace pas la file');
  assert.equal(run('lastToast'),'errors.unreachable');
  assert.equal(d.querySelector('.votes-random').disabled,false);
  run(`App.api.get=async()=>{throw new Error('offline')}`);
  d.querySelector('.album-card-play').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(d.querySelector('.album-card-play').disabled,false);
  assert.equal(run('played.length'),2);
  run(`var releasePage;
    App.api.get=async(url,args)=>{
      if(url==='/api/album') return {songs:[{id:args.id+'-song'}]};
      if(args.offset===1) return new Promise(resolve=>releasePage=resolve);
      return {albums:[{id:1,subsonicId:'a0'}],total:2};};`);
  d.querySelector('.votes-random').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  d.querySelector('.album-card-play').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  const latestCount=run('played.length');
  assert.equal(run('App.player.queue[0].id'),'a0-song');
  run("releasePage({albums:[{id:2,subsonicId:'a1'}],total:2})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('played.length'),latestCount,'le mix tardif ne remplace pas la lecture choisie ensuite');
  assert.equal(d.querySelector('.votes-random').disabled,false);
  // Même une lecture synchrone (ligne de titre, playlist) annule le mix en préparation.
  d.querySelector('.votes-random').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  run("App.player.playList([{id:'manual'}],0)");
  const manualCount=run('played.length');
  run("releasePage({albums:[{id:2,subsonicId:'a1'}],total:2})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('played.length'),manualCount);
  assert.equal(run('App.player.queue[0].id'),'manual');

  // La dernière intention prime dès le clic, même si son chargement d'album est plus lent.
  d.querySelector('.votes-random').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  run(`var releaseChosen;
    var getAlbum=App.api.get;
    App.api.get=(url,args)=>url==='/api/album' && args.id==='a0'
      ? new Promise(resolve=>releaseChosen=resolve) : getAlbum(url,args);`);
  d.querySelector('.album-card-play').click();
  run("releasePage({albums:[{id:2,subsonicId:'a1'}],total:2})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('played.length'),manualCount,'aucun mix intermédiaire pendant le chargement du choix récent');
  run("releaseChosen({songs:[{id:'chosen'}]})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('App.player.queue[0].id'),'chosen');
  // La restauration passive a commencé avant le clic sur Lire : elle ne doit pas annuler ce clic.
  run(`var restoreRemote, loadChosen, failChosen;
    App.api.post=async()=>({});
    App.api.get=(url,args)=>url==='/api/play-queue' ? new Promise(resolve=>restoreRemote=resolve)
      : new Promise((resolve,reject)=>{loadChosen=resolve;failChosen=reject;});
    var memory=new QueueMemory(App.player);memory.start();`);
  d.querySelector('.album-card-play').click();
  run("restoreRemote({songs:[{id:'old',title:'Ancien'}],index:0,position:0})");
  await new Promise(resolve=>setTimeout(resolve,10));
  run("loadChosen({songs:[{id:'recent',title:'Choix récent'}]})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('App.player.current.id'),'recent','le premier choix au démarrage est conservé');
  run(`memory.suspend();App.local.remove('queue.1');memory.start();`);
  d.querySelector('.album-card-play').click();
  run("restoreRemote({songs:[{id:'saved',title:'File sauvegardée'}],index:0,position:42})");
  await new Promise(resolve=>setTimeout(resolve,10));
  run("failChosen(new Error('album indisponible'))");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('App.player.current && App.player.current.id'),'saved',
    'un choix en erreur ne fait pas perdre la restauration passive');
  run('memory.suspend()');
  // Choix explicite dans la file au clavier : le mix déjà lancé devient périmé.
  run(`App.api.get=getAlbum;App.player.queue=[{id:'first'},{id:'second'}];App.player.index=0;
    App.player.load=function(index){this.index=index;};`);
  d.querySelector('.votes-random').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  run("QueuePanel.prototype.onKey.call({player:App.player},new KeyboardEvent('keydown',{key:'Enter'}),1)");
  run("releasePage({albums:[{id:2,subsonicId:'a1'}],total:2})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('App.player.current.id'),'second','le mix respecte le titre choisi dans la file');

  // Les recommandations de l'accueil partagent la même priorité que les cartes et les mixes.
  load('listen-later');
  run(`var recommendation=ListenLaterUI.preview({target:{kind:'album',source:'subsonic',sourceId:'advice',
    title:'Conseil'},senders:[]});document.querySelector('main').append(recommendation);
    var releaseAdvice;App.api.get=(url,args)=>args.id==='advice'
      ? new Promise(resolve=>releaseAdvice=resolve) : getAlbum(url,args);`);
  d.querySelector('.listen-later-play').click();
  run("App.player.playList([{id:'manual-advice'}],0)");
  run("releaseAdvice({songs:[{id:'old-advice'}]})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('App.player.current.id'),'manual-advice','un conseil lent ne remplace pas un choix récent');
  d.querySelector('.votes-random').click();
  await new Promise(resolve=>setTimeout(resolve,10));
  d.querySelector('.listen-later-play').click();
  const adviceCount=run('played.length');
  run("releasePage({albums:[{id:2,subsonicId:'a1'}],total:2})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('played.length'),adviceCount,'le mix attend le choix plus récent dans les recommandations');
  run("releaseAdvice({songs:[{id:'new-advice'}]})");
  await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('App.player.current.id'),'new-advice');
  console.log('OK lecture album, réservoir paginé, vote inchangé, reprise après erreur');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>dom.window.close());
