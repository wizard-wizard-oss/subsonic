const assert = require("node:assert/strict");
const fs = require("node:fs");
const {JSDOM}=require(process.argv[2]||"jsdom");
const dom=new JSDOM('<button id="acoustic-auto"></button>',{url:"https://music.example/#/acoustic",runScripts:"outside-only"});
const w=dom.window;
w.eval(fs.readFileSync("src/web-pc/static/js/core.js","utf8")+"\nwindow.App=App;");
w.App.user={id:1,roles:["stream"]};
w.App.toast=()=>{};
let work=0, fast=false, closed=false, analyzed=false;
w.App.api.post=async(path)=> {
  assert.equal(path, "/api/acoustic/v4/next");
  return ++work===1?{job:{song:"t"}}:{status:"complete"};
};
w.AcousticAudio=class {
  constructor(accelerated,automatic){fast=accelerated&&automatic;}
  async initialize(){}
  close(){closed=true;}
};
w.markAnalyzed=()=>{analyzed=true;};
const timer=w.setTimeout.bind(w);
w.setTimeout=(fn,delay)=>timer(fn,Math.min(delay,5));
w.eval(fs.readFileSync("src/web-pc/static/js/acoustic-session.js","utf8") +
  "\nanalysePassages=async()=>window.markAnalyzed();\n" +
  fs.readFileSync("src/web-pc/static/js/acoustic-auto.js","utf8")+"\nwindow.AutoTest=AcousticAuto;");
(async()=>{
  w.App.player={playing:true};
  w.AutoTest.start();
  await new Promise(resolve=>setTimeout(resolve,20));
  assert.equal(work,0,"la contribution générale cède la priorité à la lecture");
  w.App.player.playing=false;w.App.bus.emit("player",w.App.player);
  await new Promise(resolve=>setTimeout(resolve,30));
  assert.ok(fast&&analyzed);
  w.document.querySelector("button").click();
  assert.ok(closed);
  const number=work;
  await new Promise(resolve=>setTimeout(resolve,20));
  assert.equal(work,number);
  assert.equal(w.localStorage.getItem("acoustic-auto:1"),"off");
})().finally(()=>w.close());
