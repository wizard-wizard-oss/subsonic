"use strict";
// Entrée MusiCNN : fenêtres de Hann, puissance, filtres mel Slaney et compression logarithmique.
var regeneratorRuntime; // Liaison globale attendue par le runtime des générateurs de TensorFlow.js.
importScripts("tf.min.js", "descriptors.js");
const frames = 187, bands = 96, windowSize = 512, hop = 256, sampleRate = 16000;
function melFrequency(mel) {
  return mel < 15 ? mel * 200 / 3 : 1000 * Math.exp((mel - 15) * Math.log(6.4) / 27);
}
function filters() {
  const highest = 15 + 27 * Math.log(8) / Math.log(6.4);
  const edges = Array.from({length: bands + 2}, (_, i) => melFrequency(i * highest / (bands + 1)));
  return tf.tensor2d(Array.from({length: windowSize / 2 + 1}, (_, bin) => {
    const hz = bin * sampleRate / windowSize;
    return edges.slice(0, bands).map((lo, i) => {
      const mid = edges[i + 1], hi = edges[i + 2];
      return 2 * Math.max(0, Math.min((hz-lo)/(mid-lo), (hi-hz)/(hi-mid))) / (hi-lo);
    });
  }));
}
let model, bank, hann;
async function initialize() {
  let gpu = false;
  if (new URL(self.location.href).searchParams.get("gpu") === "1") {
    try { gpu = await tf.setBackend("webgl"); } catch (_) { /* calcul CPU disponible */ }
  }
  if (!gpu) await tf.setBackend("cpu");
  model = await tf.loadGraphModel(new URL("model.json", self.location.href).href);
  bank = filters();
  hann = tf.signal.hannWindow(windowSize);
}
function signature(samples) {
  return tf.tidy(() => {
    const batch = tf.signal.frame(tf.tensor1d(samples), windowSize, hop).slice([0,0],[frames,windowSize]);
    const power = tf.abs(tf.spectral.rfft(batch.mul(hann))).square();
    const mel = power.matMul(bank).mul(10000).add(1).log().div(Math.log(10));
    const input = {"model/Placeholder": mel.expandDims(0), "model/Placeholder_1": tf.scalar(false,"bool")};
    const [embedding, predictions] = model.execute(input, ["model/dense/Relu", "model/Sigmoid"]);
    const moments = tf.moments(mel, 0);
    return {vector:Array.from(embedding.dataSync()), tags:Array.from(predictions.dataSync()),
      melMean:Array.from(moments.mean.dataSync()),
      melSquare:Array.from(moments.variance.add(moments.mean.square()).dataSync())};
  });
}
// Le modèle accepte des fenêtres de trois secondes. Les fenêtres se recouvrent pour couvrir tout le passage.
const patch = (frames-1)*hop+windowSize;
function passageSignature(samples) {
  const count = Math.ceil(samples.length/patch);
  let mean;
  for (let i=0; i<count; i++) {
    const start = count === 1 ? 0 : Math.round(i*(samples.length-patch)/(count-1));
    const input = new Float32Array(patch);
    input.set(samples.subarray(start,start+patch));
    const values = signature(input);
    if (!mean) mean = Object.fromEntries(Object.entries(values).map(([key,row]) => [key,row.map(() => 0)]));
    for (const [key,row] of Object.entries(values)) row.forEach((v,k) => { mean[key][k] += v/count; });
  }
  const {vector,tags,melMean,melSquare} = mean;
  return {vector,tags,melMean,melVariance:melSquare.map((value,i) => Math.max(0,value-melMean[i]**2))};
}
self.onmessage = async ({data}) => {
  try {
    if (!model) await initialize();
    self.postMessage(data ? {...passageSignature(data), ...temporalFeatures(data), chroma:pitchClasses(data)} : {samples:(frames-1)*hop+windowSize, rate:sampleRate});
  } catch (error) { self.postMessage({error:String(error)}); }
};
