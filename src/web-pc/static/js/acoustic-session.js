"use strict";
const acousticDeviceId = (() => {
  let id;
  return () => {
    if (id) return id;
    try {
      id=localStorage.getItem("pimedia-acoustic-device");
      if (!/^[0-9a-f]{32}$/.test(id || "")) {
        id=App.requestId();
        localStorage.setItem("pimedia-acoustic-device",id);
      }
    } catch (_) { id=App.requestId(); }
    return id;
  };
})();
function nextAcousticTask(song) {
  return App.api.post("/api/acoustic/v4/next", song ? {song} : {});
}

// Une seule transmission validée par passage. Le jeton et l’index protègent aussi les reprises concurrentes.
async function analysePassages(audio, task, update, acknowledged, active=()=>true) {
  const job = task.job;
  const end=job.passage+(task.previewPassages || Infinity);
  const cancelled=()=>audio.stopped || !active();
  const release=index=>App.api.post("/api/acoustic/v4/passage",{song:job.song,token:job.token,index,release:true}).catch(()=>{});
  const save = (index, duration, details) => App.api.post("/api/acoustic/v4/passage",
    {song:job.song, token:job.token, index, duration, ...details, device:acousticDeviceId(), retry:audio.automatic===true,
      ...(details.vector && index+1>=end ? {release:true} : {})});
  let duration;
  try { duration = job.duration || 0; const actual = await audio.open(job.song, task); duration ||= Math.ceil(actual); }
  catch (error) { if (cancelled()) {await release(job.passage);return "cancelled";} await save(job.passage, 0, {vector:null}); return "failed"; }
  if (!Number.isFinite(duration) || duration <= 0) { await save(job.passage, 0, {vector:null}); return; }
  let interval = task.interval;
  for (let index = job.passage; index*interval < duration; index++) {
    if (cancelled()) {await release(index);return "cancelled";}
    const start = index*interval;
    update(index+1, Math.ceil(duration/interval));
    let samples;
    try { samples = await audio.capture(start, Math.min(task.seconds, duration-start)); }
    catch (error) { if (cancelled()) {await release(index);return "cancelled";} await save(index, duration, {vector:null}); return "failed"; }
    if (cancelled()) {await release(index);return "cancelled";}
    let details;
    try {details=await audio.request(samples);}
    catch (error) {await release(index);if (cancelled()) return "cancelled";throw error;}
    if (cancelled()) {await release(index);return "cancelled";}
    const result = await save(index, duration, details);
    if (["more","saved","paused"].includes(result.status)) acknowledged(result.status === "saved");
    if (result.status !== "more") return result.status;
    interval = result.interval || interval;
  }
}

let mixReferenceRunning=false;
async function analyseMixReference(song,active=()=>true,signal) {
  if (mixReferenceRunning || !active()) return false;
  mixReferenceRunning=true;
  if (typeof AcousticAuto!=="undefined") AcousticAuto.beginManual();
  let audio;
  const stop=()=>audio?.close();
  signal?.addEventListener("abort",stop,{once:true});
  const unsubscribe=App.bus.on("playback-request",()=>{if (!active()) stop();});
  try {
    let task=await nextAcousticTask(song);
    for (let attempt=0;task.status==="waiting" && attempt<2 && active();attempt++) {
      await new Promise(resolve=>setTimeout(resolve,1500));
      task=await nextAcousticTask(song);
    }
    if (task.status==="complete") return true;
    if (!task.job) return false;
    if (!active()) {
      await App.api.post("/api/acoustic/v4/passage",{song,token:task.job.token,index:task.job.passage,release:true});
      return false;
    }
    audio=new AcousticAudio(true,true);
    try {await audio.initialize();}
    catch (error) {
      await App.api.post("/api/acoustic/v4/passage",{song,token:task.job.token,index:task.job.passage,release:true}).catch(()=>{});
      throw error;
    }
    const result=await analysePassages(audio,task,()=>{},()=>{},active);
    return result==="paused" || result==="saved";
  } finally {
    signal?.removeEventListener("abort",stop);
    unsubscribe();
    if (audio) audio.close();
    mixReferenceRunning=false;
    if (typeof AcousticAuto!=="undefined") AcousticAuto.endManual();
  }
}

function acousticQueue(t) {
  let page = 0, sequence = 0;
  const list = App.el("ol");
  const prev = App.el("button", {text:t("prev"), onclick:() => change(-1)});
  const next = App.el("button", {text:t("next"), onclick:() => change(1)});
  function change(step) { page += step; refresh().catch(e => App.toast(App.errorText(e))); }
  async function refresh() {
    const current = ++sequence;
    const data = await App.api.get("/api/acoustic/queue", {page});
    if (current !== sequence) return;
    if (page && !data.songs.length) { page = 0; return refresh(); }
    App.clear(list);
    for (const song of data.songs) list.append(App.el("li", {text:t("queued",song)}));
    prev.disabled = page === 0; next.disabled = !data.more;
  }
  return {refresh, node:App.el("section.account-part",{},App.el("h2",{text:t("queue")}),list,prev,next)};
}

function acousticContributors(t) {
  let page=0, sequence=0;
  const summary=App.el("p"), help=App.el("p.muted"), unknown=App.el("p.muted"), list=App.el("ul.acoustic-contributors");
  const prev=App.el("button",{text:t("prev"),onclick:()=>change(-1)});
  const next=App.el("button",{text:t("next"),onclick:()=>change(1)});
  function change(step) {page+=step; refresh().catch(error=>{summary.textContent=App.errorText(error);});}
  async function refresh() {
    const id=++sequence;
    const data=await App.api.get("/api/acoustic/contributors",{page});
    if (id!==sequence) return;
    if (page && !data.devices.length) {page=0;return refresh();}
    summary.textContent=t("contributors_total",data);
    help.textContent=t("contributors_help",data);
    unknown.textContent=data.unidentified ? t("contributors_unknown",{count:data.unidentified}) : "";
    App.clear(list);
    for (const device of data.devices) {
      const label=device.server ? t("server_contributor") :
        device.id===acousticDeviceId() ? t("this_browser") : t("browser_id",{id:device.id.slice(0,8)});
      list.append(App.el("li",{text:t("contributor_rate",{...device,label})}));
    }
    prev.disabled=page===0; next.disabled=!data.more;
  }
  return {refresh,node:App.el("section.account-part",{},App.el("h2",{text:t("contributors")}),
      help,summary,unknown,list,prev,next)};
}
