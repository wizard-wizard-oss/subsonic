"use strict";
/* Contribution sur une seule tâche à la fois, visible dans le menu du compte. */
const AcousticAuto = (() => {
  let active, generation = 0, timer, enabled, bound = false, running, manual = false, playbackPriority=false;
  let metrics = {started:0,tracks:0,passages:0};
  const button = () => document.getElementById("acoustic-auto");
  const key = () => "acoustic-auto:" + App.user.id;
  const t = key => App.t("acoustic."+key);
  function paint() {
    const node = button();
    if (!node) return;
    node.hidden = !App.user || !App.can("stream");
    node.textContent = t(enabled ? "auto_pause" : "auto_resume");
  }
  function stop() {
    generation++;
    clearTimeout(timer);
    if (active) { active.close(); active = null; }
  }
  function schedule(delay) {
    clearTimeout(timer);
    if (enabled && App.user && !manual && !playbackPriority)
      timer = setTimeout(run, delay);
  }
  async function contribute(id) {
    let idle = 0;
    metrics = {started:Date.now(),tracks:0,passages:0};
    while (enabled && id===generation) {
      const task = await nextAcousticTask();
      if (id!==generation) return;
      if (!task.job) {
        if (task.status==="complete" || task.status==="storage_full" || ++idle>=8) return;
        await new Promise(resolve=>setTimeout(resolve,idle*2000));
        continue;
      }
      idle = 0;
      if (!active) {
        active = new AcousticAudio(true,true);
        await active.initialize();
      }
      const audio = active;
      await analysePassages(audio,task,()=>{},complete=>{
        metrics.passages++; if (complete) metrics.tracks++;
        App.bus.emit("acoustic-auto", metrics);
      });
      // Laisse une pause entre les titres pour la lecture et les autres usages.
      await new Promise(resolve=>setTimeout(resolve,1500));
    }
  }
  async function run() {
    if (!enabled || manual || playbackPriority || !App.can("stream") || running===generation) return;
    const id = generation;
    running=id;
    try {
      if (navigator.locks) await navigator.locks.request("pimedia-acoustic", {ifAvailable:true},
        lock=>lock ? contribute(id) : undefined);
      else await contribute(id);
    } catch (error) {
      if (id===generation && error.status!==401) App.toast(t("auto_error"),"error");
    } finally {
      if (running===id) running=undefined;
      if (id===generation) {
        if (active) {active.close(); active=null;}
        // La prochaine connexion ou navigation reprend la file, sans sondage perpétuel.
      }
    }
  }
  function start() {
    stop();
    manual=false;
    if (!button() || !App.can("stream")) {enabled=false; paint(); return;}
    let preference;
    try {preference=localStorage.getItem(key());} catch (_) {}
    enabled = preference!=="off";
    playbackPriority=hasPlayback(App.player);
    if (!bound) {
      bound=true;
      button().addEventListener("click",()=>{
        enabled=!enabled;
        try {localStorage.setItem(key(),enabled?"on":"off");} catch (_) {}
        stop(); paint(); if (enabled) schedule(0);
      });
      window.addEventListener("hashchange",()=>{manual=false; schedule(1000);});
      App.bus.on("player",player=>{
        const priority=hasPlayback(player);
        if (priority===playbackPriority) return;
        playbackPriority=priority;
        if (priority) stop(); else schedule(1500);
      });
    }
    paint();
    if (enabled && preference===null) {
      App.toast(t("auto_notice"));
      try {localStorage.setItem(key(),"on");} catch (_) {}
    }
    schedule(1500);
  }
  function hasPlayback(player) {return !!(player?.playing || player?.audioWaiting && player.current);}
  function beginManual() { manual=true; stop(); }
  function endManual() { manual=false; schedule(1500); }
  return {start,stop,beginManual,endManual,metrics:()=>metrics};
})();
