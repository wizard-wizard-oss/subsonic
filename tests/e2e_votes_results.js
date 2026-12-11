// Le classement réutilise des commandes compactes, sans les étirer sur toute la ligne.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const {JSDOM}=require(process.argv[2]||'jsdom');
const dom=new JSDOM('<main></main>',{url:'https://music.example/',runScripts:'outside-only'});
const d=dom.window.document,run=code=>vm.runInContext(code,dom.getInternalVMContext());
const load=name=>run(fs.readFileSync('src/web-pc/static/js/'+name+'.js','utf8'));
(async()=>{
  for(const name of ['core','icons','views','votes-shared','votes-results'])load(name);
  const style=d.createElement('style');style.textContent=['base','views','votes'].map(name=>fs.readFileSync('src/web-pc/static/css/'+name+'.css','utf8')).join('\n');d.head.append(style);
  run(`var played=[],queued=[],revision=0;
    App.user={id:1,roles:['stream']};App.toast=()=>{};
    App.texts={'votes.results':'Classement','votes.rank':'n°{rank}','votes.points':'{count} points',
      'album.play_named':'Lire {name}','album.queue_named':'Ajouter {name} à la file','votes.details':'Détail des votes',
      'votes.details_of':'Détail des votes pour {title}'};
    App.player={requestPlayback(){const r=++revision;return()=>r===revision;},
      playList:songs=>played.push(songs),add:songs=>queued.push(songs)};
    App.api.get=async(url,args)=>url==='/api/album'?{coverId:'cover',songs:[{id:args.id+'-song'}]}:
      {visible:true,offset:0,total:2,standings:[
        {rank:2,points:5,rankCounts:[0,1,0],album:{id:1,subsonicId:'al1',title:'Distance in Static',artist:'Bonobo'}},
        {rank:3,points:5,rankCounts:[0,1,0],album:{id:2,subsonicId:'al2',title:'Crystalpunk',artist:'Chalk'}}]};
    document.querySelector('main').append(VotesResults.build(7,()=>true));`);
  await new Promise(resolve=>setTimeout(resolve,10));
  const row=d.querySelector('.votes-standing'),actions=row.querySelector('.album-inline-actions');
  assert.ok(actions,'les actions sont regroupées sur une ligne');
  assert.equal(dom.window.getComputedStyle(actions).display,'flex');
  assert.equal(actions.querySelectorAll('button').length,2);
  for(const button of actions.querySelectorAll('button')){
    const css=dom.window.getComputedStyle(button);
    assert.equal(css.width,'36px');assert.equal(css.height,'36px');assert.equal(css.borderRadius,'50%');
    assert.ok(button.getAttribute('aria-label'));
  }
  actions.querySelector('.album-card-play').click();await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('played[0][0].id'),'al1-song');
  actions.querySelector('.album-card-queue').click();await new Promise(resolve=>setTimeout(resolve,10));
  assert.equal(run('queued[0][0].id'),'al1-song');
  assert.equal(d.querySelector('.votes-standing'),row,'les actions conservent la ligne et son détail');
  assert.equal(row.querySelector('.votes-standing-details').hidden,true);
  row.querySelector('.votes-standing-toggle').click();
  assert.equal(row.querySelector('.votes-standing-details').hidden,false);
  console.log('OK classement : commandes rondes compactes, lecture, file et détail indépendants');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>dom.window.close());
