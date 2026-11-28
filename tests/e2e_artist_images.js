// Cache des adresses de portraits : persistance, comptes, concurrence et invalidation explicite.
const assert = require("node:assert/strict"), fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const {JSDOM} = require(process.argv[2] || "jsdom");
const source = name => fs.readFileSync(path.join(__dirname, "../src/web-pc/static/js/" + name + ".js"), "utf8");
const dom = new JSDOM('<main></main>', {url:"https://music.example/", runScripts:"outside-only"});
const run = code => vm.runInContext(code, dom.getInternalVMContext());
const photo = {imageUrl:"https://images.example/artist.jpg", source:"subsonic", sourceUrl:""};
(async () => { try {
  run(source("core"));
  run(`App.user={id:1};window.calls=0;window.answer=${JSON.stringify(photo)};
    App.api.get=async()=>{calls++;return answer;};`);
  if (fs.existsSync(path.join(__dirname, "../src/web-pc/static/js/artist-images.js"))) run(source("artist-images"));
  await run('ArtistImages.get("artist")');
  run('Date.now=()=>Number.MAX_SAFE_INTEGER');
  assert.equal((await run('ArtistImages.get("artist")')).imageUrl,photo.imageUrl);
  assert.equal(run('calls'),1,"aucune expiration programmée");
  const stored = dom.window.localStorage;
  const reloaded = new JSDOM('', {url:"https://music.example/", runScripts:"outside-only"});
  try {
    const reload = code => vm.runInContext(code, reloaded.getInternalVMContext());
    for (let i=0;i<stored.length;i++) reloaded.window.localStorage.setItem(stored.key(i),stored.getItem(stored.key(i)));
    reload(source("core"));reload(source("artist-images"));
    reload('App.user={id:1};App.api.get=()=>{throw new Error("aucun accès réseau attendu");}');
    assert.equal((await reload('ArtistImages.get("artist")')).imageUrl,photo.imageUrl,
      "le cache survit au rechargement complet de la page");
  } finally { reloaded.window.close(); }
  run('App.user={id:2};answer={imageUrl:"https://images.example/other.jpg"}');
  assert.equal((await run('ArtistImages.get("artist")')).imageUrl,"https://images.example/other.jpg");
  assert.equal(run('calls'),2,"les comptes ne partagent pas leurs associations");
  run('App.user={id:1};answer={imageUrl:"https://images.example/new.jpg"}');
  assert.equal((await run('ArtistImages.get("artist",true)')).imageUrl,"https://images.example/new.jpg");
  assert.equal(run('calls'),3,"un changement explicite remplace le portrait mémorisé");
  run('ArtistImages.forget("artist","https://images.example/artist.jpg")');
  await run('ArtistImages.get("artist")');
  assert.equal(run('calls'),3,"une ancienne erreur ne supprime pas un portrait plus récent");
  run('ArtistImages.forget("artist","https://images.example/new.jpg")');
  await run('ArtistImages.get("artist")');
  assert.equal(run('calls'),4,"une image cassée peut être recherchée de nouveau");
  run('answer={imageUrl:""}');
  await run('ArtistImages.get("missing")');await run('ArtistImages.get("missing")');
  assert.equal(run('calls'),6,"une absence de portrait n’est pas mémorisée définitivement");
  run('App.api.get=()=>Promise.reject(new Error("offline"))');
  await assert.rejects(run('ArtistImages.get("offline")'));
  run('App.api.get=async()=>answer');
  await run('ArtistImages.get("offline")');
  run('window.resolvers=[];App.api.get=()=>new Promise(resolve=>resolvers.push(resolve))');
  const first=run('ArtistImages.get("pending")'), second=run('ArtistImages.get("pending")');
  assert.equal(run('resolvers.length'),1,"les recherches simultanées sont réunies");
  const refreshed=run('ArtistImages.get("pending",true)');
  run('resolvers[1]({imageUrl:"https://images.example/refreshed.jpg"})');await refreshed;
  run('resolvers[0]({imageUrl:"https://images.example/old.jpg"})');await Promise.all([first,second]);
  assert.equal((await run('ArtistImages.get("pending")')).imageUrl,"https://images.example/refreshed.jpg",
    "une ancienne requête ne remplace pas une actualisation");
  const late=run('ArtistImages.get("late")');
  run('App.user={id:2};resolvers[2]({imageUrl:"https://images.example/late.jpg"})');await late;
  run('App.user={id:1};window.retried=0;App.api.get=async()=>{retried++;return answer;}');
  await run('ArtistImages.get("late")');
  assert.equal(run('retried'),1,"une réponse arrivée après changement de compte n’alimente pas le cache");
  run('Storage.prototype.setItem=()=>{throw new Error("quota");};App.api.get=async()=>({imageUrl:"https://images.example/quota.jpg"})');
  assert.equal((await run('ArtistImages.get("quota")')).imageUrl,"https://images.example/quota.jpg",
    "un stockage refusé ne bloque pas le portrait");
  console.log("OK cache portraits : persistance sans expiration, comptes, concurrence et actualisation");
} catch(error) {console.error(error);process.exitCode=1;} finally {dom.window.close();} })();
