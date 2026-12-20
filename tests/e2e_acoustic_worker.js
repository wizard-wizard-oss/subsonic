"use strict";
const assert = require("node:assert/strict");
const {loadModel} = require("../src/web-pc/acoustic-contributor/model");

async function run() {
  const model = await loadModel();
  const samples = Float32Array.from({length:80000},(_,i)=>.2*Math.sin(i*440*2*Math.PI/16000));
  const result = await model.analyse(samples);
  assert.ok(!result.error, result.error);
  for (const [field,count] of Object.entries({vector:200,tags:50,features:3,melMean:96,melVariance:96,chroma:12,envelope:250})) {
    assert.equal(result[field].length,count,field);
    assert.ok(result[field].every(Number.isFinite),field);
  }
  assert.ok(result.tags.every(value=>value>=0&&value<=1));
  assert.ok(result.chroma[9]>.9,"le la à 440 Hz doit dominer les classes de hauteur");
  assert.ok(result.envelope.every(value=>value>.1&&value<.2));
}
run().catch(error=>{console.error(error);process.exitCode=1;});
