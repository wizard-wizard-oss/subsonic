const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const {JSDOM}=require(process.argv[2]||'jsdom');
const dom=new JSDOM('',{url:'https://music.example/',runScripts:'outside-only'});
const run=code=>vm.runInContext(code,dom.getInternalVMContext());
(async()=>{
  run(fs.readFileSync('src/web-pc/static/js/core.js','utf8'));
  run(`var Player={shuffled:items=>items.slice().reverse()};var tops=0,active=0,maximum=0;
    App.api.get=async(url,args)=>{
      if(url!=='/api/votes/album-song'){tops++;throw new Error('aucun top artiste');}
      active++;maximum=Math.max(maximum,active);await new Promise(r=>setTimeout(r,1));active--;
      if(args.album==='missing')return {song:null,selection:'missing'};
      return {song:{id:args.album+'-hit',coverId:'cover'},selection:'deezer'};
    };`);
  run(fs.readFileSync('src/web-pc/static/js/vote-playback.js','utf8'));
  const songs=await run("VotePlayback.songs(17,Array.from({length:75},(_,i)=>'album'+i),4,()=>true)");
  assert.equal(songs.length,75,'un titre pour chacun des 75 albums, sans plafond');
  assert.equal(new Set(Array.from(songs,s=>s.id.split('-')[0])).size,75);
  assert.ok(songs.some(song=>song.id==='album0-hit'),'le titre populaire de cet album est privilégié');
  assert.equal(run('tops'),0,'aucune demande de classement par artiste');
  assert.ok(run('maximum')<=4,'le serveur est ménagé');
  assert.ok(songs.every(song=>song.coverId==='cover'));
  assert.equal((await run("VotePlayback.songs(17,['missing','album1'],4,()=>true)")).length,1);
  assert.equal((await run("VotePlayback.songs(17,['album1'],4,()=>false)")).length,0);
  console.log('OK un titre par album, préférence Deezer, repli et concurrence bornée');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>dom.window.close());
