"use strict";
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = path.resolve(__dirname,"../static/acoustic");

// Le worker du navigateur reste la seule implémentation du calcul V4.
async function loadModel() {
  const tf = require(path.join(root,"tf.min.js"));
  await tf.setBackend("cpu");
  const metadata = JSON.parse(fs.readFileSync(path.join(root,"model.json"),"utf8"));
  const weights = fs.readFileSync(path.join(root,"group1-shard1of1.bin"));
  const graph = await tf.loadGraphModel({load:async()=>({modelTopology:metadata.modelTopology,
    weightSpecs:metadata.weightsManifest.flatMap(group=>group.weights),
    weightData:weights.buffer.slice(weights.byteOffset,weights.byteOffset+weights.byteLength)})});
  let result;
  const context = vm.createContext({tf,Float32Array,URL,graph,self:{postMessage:value=>{result=value;}},
    importScripts(...files) {
      for (const file of files) if (file !== "tf.min.js") run(file);
    }});
  function run(file) { vm.runInContext(fs.readFileSync(path.join(root,file),"utf8"),context); }
  run("worker.js");
  vm.runInContext("model=graph; bank=filters(); hann=tf.signal.hannWindow(windowSize);",context);
  async function analyse(samples) {
    await context.self.onmessage({data:samples});
    if (result.error) throw Error(result.error);
    return result;
  }
  const input = await analyse(null);
  return {rate:input.rate, analyse};
}
module.exports = {loadModel};
