"use strict";
Views.acoustic = (() => {
  const t = (key, params) => App.t("acoustic." + key, params);
  const api = "/api/acoustic/";
  let audio, offRate, observer, observation = 0;
  function stop() {
    if (audio) audio.close();
    audio = null;
  }
  function examplesPanel() {
    const results = App.el("div.acoustic-examples");
    const refresh = App.el("button",{text:t("examples_refresh"),onclick:load});
    async function load() {
      refresh.disabled = true;
      try {
        const {pairs} = await App.api.get(api+"pairs");
        App.clear(results);
        if (!pairs.length) results.append(App.el("p",{text:t("examples_empty")}));
        for (const pair of pairs) {
          const card = App.el("div.account-part",{},
            App.el("h3",{text:t("similarity",{score:pair.similarity})}),
            pair.differentGenre ? App.el("p",{text:t("different_genres")}) : null);
          for (const song of pair.songs) card.append(App.el("p", {text:[song.artist,song.title,song.genre].filter(Boolean).join(" — ")}),
            App.el("audio",{controls:true,preload:"none",src:"/api/stream?id="+encodeURIComponent(song.id)}));
          results.append(card);
        }
      } catch (error) { results.textContent = App.errorText(error); }
      finally { refresh.disabled = false; }
    }
    load();
    return App.el("section.account-part",{},App.el("h2",{text:t("examples")}),App.el("p",{text:t("examples_help")}),refresh,results);
  }
  function searchPanel() {
    const results = App.el("div"), seeds = App.el("select", {"aria-label":t("seed")});
    const query = App.el("input", {placeholder:t("seed"), "aria-label":t("seed")});
    const artist = App.el("input",{type:"checkbox"}), genre = App.el("input",{type:"checkbox"});
    async function load() {
      try {
        const songs = query.value.trim() ? (await App.api.get("/api/search", {q:query.value.trim()})).songs :
          (await App.api.get(api+"matches")).songs;
        App.clear(seeds);
        for (const song of songs) seeds.append(App.el("option", {value:song.id, text:song.artist+" — "+song.title}));
      } catch (error) { results.textContent = App.errorText(error); }
    }
    async function compare() {
      if (!seeds.value) return;
      try {
        const data = await App.api.get(api+"matches", {song:seeds.value, includeArtist:Number(artist.checked), otherGenre:Number(genre.checked)});
        App.clear(results);
        results.append(App.el("p", {text:seeds.selectedOptions[0].textContent}),
          App.el("audio", {controls:true, preload:"none", src:"/api/stream?id="+encodeURIComponent(seeds.value)}));
        if (!data.songs.length) results.append(App.el("p", {text:t("empty")}));
        for (const song of data.songs) results.append(App.el("p", {}, App.el("span", {text:song.artist+" — "+song.title}),
          App.el("audio", {controls:true, preload:"none", src:"/api/stream?id="+encodeURIComponent(song.id)})));
      } catch (error) { results.textContent = App.errorText(error); }
    }
    return App.el("section.account-part", {}, App.el("h2", {text:t("search")}), query,
      App.el("button", {text:t("find"), onclick:load}), seeds,
      App.el("label",{},artist,t("artist")), App.el("label",{},genre,t("genre")), App.el("button", {text:t("compare"), onclick:compare}), results);
  }
  function render(main, route) {
    App.clear(main);
    if (!App.user.isAdmin) return;
    const count = App.el("p"), progress = App.el("progress"), note = App.el("p", {"aria-live":"polite"});
    const queue = acousticQueue(t), contributors = acousticContributors(t), gpu = App.el("input",{type:"checkbox"});
    const eta = App.el("p"), work = App.el("p"), inventory = App.el("p.muted"), storage = App.el("p.acoustic-storage");
    const batch = App.el("input",{type:"number",min:1,step:1,value:30,required:true,"aria-label":t("batch")});
    const autoRate = App.el("p.muted.acoustic-auto-rate");
    function updateAuto(data) {
      if (!data.started) return;
      const minutes=Math.max(1,(Date.now()-data.started)/60000);
      autoRate.textContent=t("auto_rate",{tracks:data.tracks,passages:data.passages,tracksRate:(data.tracks/minutes).toFixed(1),passagesRate:(data.passages/minutes).toFixed(1)});
    }
    if (typeof AcousticAuto !== "undefined") {
      updateAuto(AcousticAuto.metrics());
      offRate=App.bus.on("acoustic-auto",updateAuto);
    }
    const rate = App.el("p.acoustic-rate"), local = App.el("progress.acoustic-local", {max:30,value:0});
    let started = 0, tracks = 0, passages = 0;
    function updateRate() {
      const minutes = Math.max(1,(Date.now()-started)/60000);
      rate.dataset.passages = passages;
      rate.textContent = t("local_rate", {tracks, passages, tracksRate:(tracks/minutes).toFixed(1),
        passagesRate:(passages/minutes).toFixed(1)});
    }
    async function refresh() {
      const data = await App.api.get(api+"progress");
      const counts = Object.fromEntries(["analysed", "usable", "done", "detailed", "known", "total", "remaining", "unanalysed", "enrichment", "failed"]
        .map(key => [key, data[key]?.toLocaleString("fr-FR")]));
      count.textContent = t("analysed", counts);
      work.textContent = t("work", counts);
      inventory.textContent = t(data.scanning ? "inventory" : "inventory_complete", counts);
      eta.textContent = data.remainingSeconds > 0 ? t("eta",{hours:(data.remainingSeconds/3600).toLocaleString(undefined,{maximumFractionDigits:1})}) : "";
      progress.max = Math.max(data.total, 1); progress.value = data.detailed;
      if (data.storage) {
        const gib = bytes => (bytes/1024**3).toLocaleString("fr-FR",{maximumFractionDigits:2});
        storage.textContent = t("storage",{free:gib(data.storage.freeBytes), total:gib(data.storage.totalBytes), database:gib(data.storage.databaseBytes), minimum:gib(data.storage.minimumFreeBytes)}) +
          (data.storage.paused ? " · "+t("storage_paused") : "");
      }
      if (audio && started) updateRate();
      contributors.refresh().catch(() => {});
      if (data.known || !data.scanning) queue.refresh().catch(() => {});
    }
    const start = App.el("button.primary", {text:t("start"), onclick:run});
    async function run() {
      if (audio) { stop(); note.textContent = t("paused"); start.textContent = t("start"); return; }
      if (!batch.reportValidity()) return;
      const limit = batch.valueAsNumber;
      if (typeof AcousticAuto !== "undefined") AcousticAuto.beginManual();
      let current;
      try {
        current = audio = new AcousticAudio(gpu.checked);
        start.textContent = t("pause");
        note.textContent = t("loading");
        await current.initialize();
        note.textContent = t("running");
        let idle = 0, processed = 0;
        started = Date.now(); tracks = passages = 0; local.max = limit; local.value = 0; updateRate();
        batch.disabled = true;
        while (!route.stale && audio === current) {
          const task = await App.api.post(api+"v3/next", {});
          if (audio !== current) break;
          if (task.status === "storage_full") { note.textContent = t("storage_paused"); break; }
          if (task.status === "complete") { note.textContent = t("complete"); break; }
          if (task.job) {
            await analysePassages(current, task, (index,total) => {
              note.textContent = t("passage",{index,total});
            }, complete => { passages++; if (complete) tracks++; updateRate(); });
            if (current.stopped) break;
            processed++; local.value = processed;
          }
          await refresh();
          if (processed >= limit) { note.textContent = t("batch_done",{count:processed}); break; }
          idle = task.status === "waiting" ? idle+1 : 0;
          if (task.status === "waiting" && note.textContent === t("loading")) note.textContent = t("running");
          if (idle >= 26) { note.textContent = t("waiting"); break; }
          if (idle) await new Promise(resolve => setTimeout(resolve, Math.min(idle, 20)*1000));
        }
      } catch (error) {
        if (!current || !current.stopped) note.textContent = t("error") + " " + error.message;
      } finally {
        if (audio === current) stop();
        if (!audio) {
          start.textContent = t("start"); batch.disabled = false;
          if (typeof AcousticAuto !== "undefined") AcousticAuto.endManual();
        }
      }
    }
    App.append(main, [App.el("h1", {text:t("title")}), App.el("p",{text:t("intro")}), count, inventory, progress, work, storage, eta, autoRate, App.el("p",{text:t("local_batch")}), local, rate, note, App.el("label",{},batch,t("batch")), App.el("label",{},gpu,t("gpu")), start,
      App.el("button", {text:t("refresh"), onclick:() => startObservation()}),
      App.el("button", {text:t("rescan"), onclick:async () => {
        try { await App.api.post(api+"restart", {}); await refresh(); } catch (e) { note.textContent=App.errorText(e); }
      }}), contributors.node, queue.node, examplesPanel(), searchPanel()]);
    async function observe(delay,id) {
      if (route.stale || id!==observation) return;
      try { await refresh(); } catch (e) { note.textContent = App.errorText(e); return; }
      if (!route.stale && id===observation && delay <= 30000) observer=setTimeout(() => observe(delay+2000,id),delay);
    }
    function startObservation() {clearTimeout(observer); observe(2000,++observation);}
    startObservation();
  }
  return {render, destroy(){stop(); clearTimeout(observer); observation++; if (offRate) offRate(); offRate=null;}};
})();
