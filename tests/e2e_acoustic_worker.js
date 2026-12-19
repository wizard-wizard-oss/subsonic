"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const root = path.resolve("src/web-pc/static/acoustic");
const tf = require(path.join(root,"tf.min.js"));

async function run() {
  await tf.setBackend("cpu");
  const metadata = JSON.parse(fs.readFileSync(path.join(root,"model.json"),"utf8"));
  const weights = fs.readFileSync(path.join(root,"group1-shard1of1.bin"));
  const graph = await tf.loadGraphModel({load:async()=>({modelTopology:metadata.modelTopology,
    weightSpecs:metadata.weightsManifest.flatMap(group=>group.weights),
    weightData:weights.buffer.slice(weights.byteOffset,weights.byteOffset+weights.byteLength)})});
  let result;
  const context = vm.createContext({tf, Float32Array, URL, graph, self:{postMessage:value=>{result=value;}},
    importScripts(...files) { for (const file of files) if(file!=="tf.min.js") vm.runInContext(fs.readFileSync(path.join(root,file),"utf8"),context); }});
  vm.runInContext(fs.readFileSync(path.join(root,"worker.js"),"utf8"),context);
  vm.runInContext("model=graph; bank=filters(); hann=tf.signal.hannWindow(windowSize);",context);
  const samples = Float32Array.from({length:80000},(_,i)=>.2*Math.sin(i*440*2*Math.PI/16000));
  await context.self.onmessage({data:samples});
  assert.ok(!result.error, result.error);
  for (const [field,count] of Object.entries({vector:200,tags:50,features:3,melMean:96,melVariance:96,chroma:12,envelope:250})) {
    assert.equal(result[field].length,count,field);
    assert.ok(result[field].every(Number.isFinite),field);
  }
  assert.ok(result.tags.every(value=>value>=0&&value<=1));
  assert.ok(result.chroma[9]>.9,"le la à 440 Hz doit dominer les classes de hauteur");
  assert.ok(result.envelope.every(value=>value>.1&&value<.2));
  graph.dispose();
}
run().catch(error=>{console.error(error);process.exitCode=1;});
