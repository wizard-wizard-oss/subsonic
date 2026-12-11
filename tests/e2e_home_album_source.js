// La lecture lit les pages non affichées, sans modifier la rangée ni les exclusions de l'écran.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const {JSDOM}=require(process.argv[2]||'jsdom');
const dom=new JSDOM('<main></main>',{url:'https://music.example/',runScripts:'outside-only'});
const run=code=>vm.runInContext(code,dom.getInternalVMContext());
const load=name=>run(fs.readFileSync('src/web-pc/static/js/'+name+'.js','utf8'));
(async()=>{
  load('core');load('home-album-source');
  run(`var calls=[];App.api.get=async(url,args)=>{
    calls.push({url,args});
    if(url==='/api/albums')return {albums:[{id:'new'+args.page}],hasMore:args.page===0};
    if(url==='/api/artist')return {albums:[{id:'comp-hidden'}]};
    return {recent:[{id:'older'}],nextBefore:null};
  };App.api.post=async(url,args)=>{calls.push({url,args});return {albums:[{id:'hidden'}],next:null,albumKeys:['new-key'],artistKeys:['new-artist']};};
  var exclusions=new Set(['already-excluded']);
  var source=HomeAlbumSource.selection(()=>({excluded:new Set(exclusions),artists:new Set()}));
  source.append({albums:[{id:'visible'}],next:{cursor:1}});`);
  assert.deepEqual(Array.from(await run('source.all(()=>true)')),['visible','hidden']);
  assert.deepEqual(Array.from(run('[...exclusions]')),['already-excluded']);
  assert.deepEqual(Array.from(run('[...source.ids]')),['visible']);
  assert.equal(run('source.next.cursor'),1);
  run("var recent=HomeAlbumSource.recent();recent.append({albums:[{id:'today'}],next:9});");
  assert.deepEqual(Array.from(await run('recent.all(()=>true)')),['today','older']);
  run("var newest=HomeAlbumSource.newest();newest.append({albums:[{id:'new0'}],next:0});");
  assert.deepEqual(Array.from(await run('newest.all(()=>true)')),['new0','new1']);
  run("var comps=HomeAlbumSource.compilations();comps.append({albums:[{id:'shown-comp'}],next:'fcomp'});");
  assert.deepEqual(Array.from(await run('comps.all(()=>true)')),['shown-comp','comp-hidden']);
  const before=run('calls.length');
  assert.equal(await run('source.all(()=>false)'),null);
  assert.equal(run('calls.length'),before);
  run(`var blocked=new HomeAlbumSource(async()=>({albums:[],next:1}));blocked.append({albums:[],next:1});`);
  await assert.rejects(run('blocked.all(()=>true)'),error=>error.code==='subsonic.unreachable',
    'une pagination qui ne progresse pas ne boucle pas indéfiniment');
  run(`var active=true,release;var slow=new HomeAlbumSource(()=>new Promise(resolve=>release=resolve));
    slow.append({albums:[{id:'shown'}],next:1});var pending=slow.all(()=>active);active=false;
    release({albums:[{id:'late'}],next:null});`);
  assert.equal(await run('pending'),null,'une réponse tardive n’est pas utilisée après annulation');
  console.log('OK réservoir complet, pages non affichées, exclusions et affichage conservés');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(()=>dom.window.close());
