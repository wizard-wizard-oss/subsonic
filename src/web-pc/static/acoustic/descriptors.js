"use strict";
// L'enveloppe des niveaux à 20 ms permet d'estimer la périodicité rythmique.
function rmsLevels(samples, rate, envelopeRate) {
  const block = Math.max(1,Math.round(rate/envelopeRate));
  const levels = [];
  let power = 0;
  for (let i=0; i<samples.length; i+=block) {
    let energy = 0;
    const end = Math.min(samples.length,i+block);
    for (let j=i; j<end; j++) energy += samples[j]*samples[j];
    power += energy;
    levels.push(Math.sqrt(energy/(end-i)));
  }
  return {levels,power};
}
function temporalFeatures(samples) {
  const {levels,power}=rmsLevels(samples,sampleRate,50);
  const energy = Math.max(0, Math.min(1, (10*Math.log10(power/samples.length+1e-12)+60)/60));
  const avg = levels.reduce((a,b)=>a+b,0)/levels.length;
  const centered = levels.map(x=>x-avg);
  if (Math.sqrt(centered.reduce((sum,value)=>sum+value*value,0)/centered.length) < avg*.015) return {features:[energy,0,0], envelope:levels};
  let best = 0, period = 0;
  for (let lag=15; lag<=50 && lag*2<centered.length; lag++) {
    let cross=0, left=0, right=0;
    for (let i=lag; i<centered.length; i++) {
      const a=centered[i], b=centered[i-lag];
      cross+=a*b; left+=a*a; right+=b*b;
    }
    const score = cross/(Math.sqrt(left*right)||1);
    if (score>best) { best=score; period=lag; }
  }
  return {features:[energy, Math.min(1,best), period ? (period-15)/35 : 0], envelope:levels};
}

// Répartition des pics spectraux entre les 12 classes de hauteur, de do à si.
function pitchClasses(samples) {
  const size = 4096, step = 2048;
  const spectrum = tf.tidy(() => {
    const padded = new Float32Array(Math.max(size,samples.length));
    padded.set(samples);
    const frames = tf.signal.frame(tf.tensor1d(padded),size,step);
    const power = tf.abs(tf.spectral.rfft(frames.mul(tf.signal.hannWindow(size)))).square();
    return Array.from(power.mean(0).dataSync());
  });
  const chroma = Array(12).fill(0);
  for (let bin=1; bin<spectrum.length-1; bin++) {
    const hz = bin*sampleRate/size;
    if (hz<55 || hz>4000 || spectrum[bin]<=spectrum[bin-1] || spectrum[bin]<=spectrum[bin+1]) continue;
    const left = Math.log(spectrum[bin-1]+1e-12), peak = Math.log(spectrum[bin]+1e-12), right = Math.log(spectrum[bin+1]+1e-12);
    const offset = Math.max(-.5,Math.min(.5,.5*(left-right)/(left-2*peak+right)));
    const note = Math.round(69+12*Math.log2((bin+offset)*sampleRate/size/440));
    chroma[(note%12+12)%12] += Math.sqrt(spectrum[bin]);
  }
  const total = chroma.reduce((sum,value)=>sum+value,0);
  return total ? chroma.map(value=>value/total) : chroma;
}
