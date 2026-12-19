"use strict";
const AcousticMix = (() => {
  const el=App.el, t=key=>App.t("acoustic."+key);
  async function play(song, weights) {
    App.toast(App.t("mix.building"));
    const data = await App.api.post("/api/acoustic/mix",weights ? {song,weights} : {song});
    if (data.songs.length) App.player.playList(data.songs,0);
    if (data.partial) App.toast(t("mix_partial"));
  }
  async function quick(song, button) {
    button.disabled = true;
    try { await play(song.id); }
    catch (error) { App.toast(App.errorText(error),"error"); }
    finally {button.disabled=false;}
  }
  function panel(route) {
    const box = el("section.account-part.acoustic-mix",{},el("h2",{text:t("mix_title")}),
      el("p",{text:t("mix_help")}));
    const controls = el("div"), results=el("div"), selected=el("p");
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
    const button=el("button.primary",{text:t("mix_play"),disabled:true});
    box.append(search,find,results,selected,controls,button);
    App.api.get("/api/acoustic/mix/options").then(options=>{
      if (route.stale) return;
      const inputs={};
      for (const [axis,value] of Object.entries(options.weights)) {
        const output=el("output",{text:String(value)});
        const slider=el("input",{type:"range",min:0,max:options.maximum,step:1,value,
          "aria-label":t("axis_"+axis),oninput:()=>{output.textContent=slider.value;}});
        inputs[axis]=slider;
        controls.append(el("p",{},el("label",{},t("axis_"+axis),slider,output)));
      }
      button.disabled=false;
      button.onclick=async()=>{
        if (!seed) {App.toast(t("mix_seed"),"error");return;}
        const weights=Object.fromEntries(Object.entries(inputs).map(([key,input])=>[key,Number(input.value)]));
        if (!Object.values(weights).some(Boolean)) {App.toast(t("mix_weights"),"error");return;}
        button.disabled=true;
        try {await play(seed,weights);}
        catch(error) {App.toast(App.errorText(error),"error");}
        finally {button.disabled=false;}
      };
    }).catch(error=>{if (!route.stale) controls.textContent=App.errorText(error);});
    return box;
  }
  return {panel,quick};
})();
