"use strict";
const AcousticMix = (() => {
  const el=App.el, t=key=>App.t("acoustic."+key);
  async function play(song, criteria={},active=()=>true,report=null) {
    const current = App.player.requestPlayback();
    const loading = report ? null : App.loadingToast(App.t("mix.building"));
    const off = App.bus.on("playback-request",()=>{if (!current()) loading?.close();});
    try {return await build(song,criteria,()=>current() && active(),report || loading.update);}
    catch(error) {if (current() && active()) throw error;return false;}
    finally {off();loading?.close();}
  }

  async function build(song,criteria,active,report) {
    const request=()=>App.api.post("/api/acoustic/mix",{song,...criteria});
    report(App.t("mix.building"));
    let data;
    try {data=await request();}
    catch (error) {
      if (!["acoustic.mix_energy_pending","acoustic.mix_tempo_pending"].includes(error.code) ||
          typeof analyseMixReference==="undefined" || !active()) throw error;
      report(t("mix_reference_analysis"));
      if (!await analyseMixReference(song,active)) throw error;
      if (!active()) return false;
      report(App.t("mix.building"));
      data=await request();
    }
    if (!active()) return false;
    if (!data.songs.length && data.reserve?.length && typeof analyseMixReference!=="undefined") {
      for (const candidate of data.reserve.slice(0,2)) {
        if (!active()) return false;
        report(t("mix_candidate_analysis"));
        if (!await analyseMixReference(candidate,active)) continue;
        if (!active()) return false;
        report(App.t("mix.building"));
        data=await request();
        if (data.songs.length) break;
      }
    }
    if (!active()) return false;
    if (!data.songs.length) throw new ApiError(400,"acoustic.mix_progression_limited");
    App.player.playList(data.songs,0,false,data.transitions,criteria.preset ? {
      reference:song,preset:criteria.preset,enrichment:data.enrichment || [],reserve:data.reserve || []} : null);
    if (data.partial) App.toast(t(criteria.preset ? "preset_partial" : "mix_partial"));
    return true;
  }
  async function run(song, button, criteria={}) {
    button.disabled = true;
    try { await play(song.id,criteria); }
    catch (error) { App.toast(App.errorText(error),"error"); }
    finally {button.disabled=false;}
  }
  function quick(song,button) {return run(song,button);}

  function presetChoices(container, presets, launch) {
    const include=el("input",{type:"checkbox",checked:true});
    container.append(el("p",{},el("label",{},include," "+t("preset_include_reference"))));
    return presets.map(preset=>{
      const action=el("button",{type:"button",text:t("preset_"+preset),
        onclick:()=>launch({preset,includeReference:include.checked})});
      action.dataset.preset=preset;
      container.append(el("p",{},action,el("span",{text:" "+t("preset_"+preset+"_help")})));
      return action;
    });
  }

  async function choose(song,button) {
    if (!song || song.ext) return;
    const status=el("p.loading-indicator",{role:"status",text:t("mix_options_loading")});
    const content=el("div.acoustic-mix",{},el("p",{text:[song.artist,song.title].filter(Boolean).join(" — ")}),
      el("p",{},el("button.primary",{type:"button",text:t("same_mood"),onclick:()=>launch({})})),status);
    let active=true,launching=false,hasLaunched=false;
    function showStatus(message,busy=false) {
      status.classList.toggle("loading-indicator",busy);
      status.textContent=message;
    }
    async function launch(criteria) {
      if (launching) return;
      launching=true;
      hasLaunched=true;
      content.querySelectorAll("button").forEach(action=>action.disabled=true);
      button.disabled=true;
      try {
        if (await play(song.id,criteria,()=>active,message=>showStatus(message,true)) && active) Dialogs.close();
        showStatus("");
      } catch(error) {
        if (active) showStatus(App.errorText(error));
      } finally {
        launching=false;
        content.querySelectorAll("button").forEach(action=>action.disabled=false);
        button.disabled=false;
      }
    }
    Dialogs.open(t("preset_title"),content,()=>{active=false;});
    try {
      const options=await App.api.get("/api/acoustic/mix/options");
      if (active && options.presets?.length) {
        presetChoices(content,options.presets,launch).forEach(action=>action.disabled=launching);
      }
      if (active && !hasLaunched) showStatus("");
    } catch (error) {if (active && !hasLaunched) showStatus(App.errorText(error));}
  }
  function seedPicker(route) {
    const results=el("div"), selected=el("p");
    let seed, sequence=0;
    const search=el("input",{type:"search",placeholder:t("mix_seed"),"aria-label":t("mix_seed")});
    const find=el("button",{text:t("find"),onclick:async()=>{
      const q=search.value.trim();
      if (!q) return;
      const id=++sequence;
      try {
        const {songs}=await App.api.get("/api/search",{q});
        if (route.stale || id!==sequence) return;
        App.clear(results);
        for (const song of songs) results.append(el("button.chip",{type:"button",
          text:song.artist+" — "+song.title,onclick:()=>{
            seed=song.id;
            selected.textContent=song.artist+" — "+song.title;
            App.clear(results);
          }}));
      } catch(error) {App.toast(App.errorText(error),"error");}
    }});
    return {nodes:[search,find,results,selected],get seed(){return seed;}};
  }

  function manualWeights(controls,options) {
    const inputs={};
    for (const [axis,value] of Object.entries(options.weights)) {
      const output=el("output",{text:String(value)});
      const slider=el("input",{type:"range",min:0,max:options.maximum,step:1,value,
        "aria-label":t("axis_"+axis),oninput:()=>{output.textContent=slider.value;}});
      inputs[axis]=slider;
      controls.append(el("p",{},el("label",{},t("axis_"+axis),slider,output)));
    }
    return ()=>Object.fromEntries(Object.entries(inputs).map(([key,input])=>[key,Number(input.value)]));
  }

  function configurePanel(route,picker,presets,controls,button) {
    App.api.get("/api/acoustic/mix/options").then(options=>{
      if (route.stale) return;
      const actions=[button];
      async function launch(criteria) {
        const seed=picker.seed;
        if (!seed) {App.toast(t("mix_seed"),"error");return;}
        actions.forEach(action=>action.disabled=true);
        try {await play(seed,criteria);}
        catch(error) {App.toast(App.errorText(error),"error");}
        finally {actions.forEach(action=>action.disabled=false);}
      }
      if (options.presets?.length) {
        presets.append(el("h3",{text:t("preset_title")}));
        actions.push(...presetChoices(presets,options.presets,launch));
        controls.append(el("h3",{text:t("mix_manual")}));
      }
      const readWeights=manualWeights(controls,options);
      button.disabled=false;
      button.onclick=async()=>{
        const weights=readWeights();
        if (!Object.values(weights).some(Boolean)) {App.toast(t("mix_weights"),"error");return;}
        await launch({weights});
      };
    }).catch(error=>{if (!route.stale) controls.textContent=App.errorText(error);});
  }

  function panel(route) {
    const box=el("section.account-part.acoustic-mix",{},el("h2",{text:t("mix_title")}),
      el("p",{text:t("mix_help")}));
    const picker=seedPicker(route), presets=el("div"), controls=el("div");
    const button=el("button.primary",{text:t("mix_play"),disabled:true});
    box.append(...picker.nodes,presets,controls,button);
    configurePanel(route,picker,presets,controls,button);
    return box;
  }
  return {panel,quick,choose};
})();
