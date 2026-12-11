// Le top réserve une ligne entière au titre ; les commandes restent sur une seconde ligne.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm');
const {JSDOM} = require(process.argv[2] || 'jsdom');
const dom = new JSDOM('<main></main>', {runScripts:'outside-only',url:'https://music.example/'});
const d=dom.window.document, run=code=>vm.runInContext(code,dom.getInternalVMContext());
try {
  for (const name of ['core','icons','views','votes-shared','votes-ballot']) {
    run(fs.readFileSync('src/web-pc/static/js/'+name+'.js','utf8'));
  }
  const style=d.createElement('style');
  style.textContent=['base','views','votes'].map(name=>fs.readFileSync('src/web-pc/static/css/'+name+'.css','utf8')).join('\n');
  d.head.append(style);
  run(`App.user={id:1,roles:['stream']};
    App.texts={'votes.my_top':'Mon top {count}','votes.top_hint':'Choisissez les albums de votre top.',
      'votes.rank':'n°{rank}','votes.points':'{count} points','votes.remove':'Retirer {title}',
      'votes.empty_slot':'À choisir','votes.validate':'Valider mon vote',
      'album.play_named':'Lire {name}','album.queue_named':'Ajouter {name} à la file'};
    var album={id:1,subsonicId:'al1',title:'Unknown Pleasures',artist:'Joy Division'};
    var ballot=new VotesBallot({campaign:{id:1,topSize:3},rankPoints:[3,2,1]},[album],new Map(),()=>{},()=>{});
    document.querySelector('main').append(ballot.root);`);
  const item=d.querySelector('.votes-top-item'), entry=item.querySelector('.votes-top-entry');
  assert.equal(dom.window.getComputedStyle(item).gridTemplateColumns,'minmax(0, 1fr)',
    'une seule colonne : le titre et les commandes occupent des lignes distinctes');
  assert.equal(dom.window.getComputedStyle(entry).display,'grid','les points restent sous le titre, sans réduire sa largeur');
  assert.equal(entry.querySelector('strong').textContent,'Unknown Pleasures');
  assert.equal(item.querySelector('.votes-top-actions').querySelectorAll('button').length,2);
  assert.equal(entry.querySelector('button'),null,'pas de boutons imbriqués dans le retrait du top');
  console.log('OK top : titre sur toute la ligne et commandes séparées');
} catch(error) { console.error(error);process.exitCode=1; }
finally { dom.window.close(); }
