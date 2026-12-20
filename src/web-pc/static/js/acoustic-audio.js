"use strict";
// Un lecteur privé parcourt les passages du titre. La fermeture libère le flux et le worker.
class AcousticAudio {
  constructor(accelerated = false, automatic = false) {
    this.automatic = automatic;
    this.accelerated = accelerated;
    this.abort = new AbortController();
    this.context = null;
    this.media = null;
    this.worker = new Worker("/static/acoustic/worker.js?sampling=4&gpu=" + Number(accelerated));
    this.stopped = false;
  }
  request(data) {
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(()=>finish(new Error("model timeout")),90000);
      function finish(error,result) {
        clearTimeout(timeout);
        if (error) reject(error); else resolve(result);
      }
      this.reject = finish;
      this.worker.onerror = () => finish(new Error("model"));
      this.worker.onmessage = event => finish(event.data.error ? new Error(event.data.error) : null,event.data);
      this.worker.postMessage(data);
    });
  }
  async initialize() {
    if (!this.automatic) {
      this.context = new AudioContext();
      this.media = new Audio();
      this.media.preload = "metadata";
      this.source = this.context.createMediaElementSource(this.media);
      await this.context.resume();
    }
    this.input = await this.request(null);
  }
  async decode(url, limit) {
    const response = await fetch(url, {signal:this.abort.signal});
    if (!response.ok) throw new Error("media");
    const reader = response.body.getReader();
    let size = 0;
    const chunks = [];
    if (Number(response.headers.get("Content-Length")) <= limit) {
      for (;;) {
        const {value,done} = await reader.read();
        if (done) {
          const bytes = await new Blob(chunks).arrayBuffer();
          return new OfflineAudioContext(1,1,this.input.rate).decodeAudioData(bytes);
        }
        size += value.length;
        if (size > limit) break;
        chunks.push(value);
      }
    }
    await reader.cancel();
    return null;
  }
  decodedPassage(start, seconds) {
    const offset = Math.round(start*this.input.rate);
    if (offset >= this.decoded.length) throw new Error("empty");
    const samples = new Float32Array(Math.ceil(seconds*this.input.rate));
    for (let channel=0; channel<this.decoded.numberOfChannels; channel++) {
      const values = this.decoded.getChannelData(channel).subarray(offset,offset+samples.length);
      for (let i=0; i<values.length; i++) samples[i] += values[i]/this.decoded.numberOfChannels;
    }
    return samples;
  }
  async open(song, task) {
    this.decoded = null;
    const url = "/api/acoustic/audio?" + new URLSearchParams({id:song,token:task.job.token});
    this.preview=null;
    if (task.previewPassages && task.previewSampleRate===this.input.rate && task.job.duration>0) {
      this.preview={url,interval:task.interval};
      return task.job.duration;
    }
    if (this.accelerated && task.job.duration > 0 && task.job.duration <= task.fastDuration) {
      try { this.decoded = await this.decode(url, task.fastBytes); }
      catch (error) { if (this.stopped) throw error; }
      if (this.stopped) throw new Error("stopped");
      if (this.decoded) return this.decoded.duration;
    }
    if (this.automatic) throw new Error("fast unavailable");
    const media = this.media;
    try {
      await new Promise((resolve, reject) => {
        this.reject = reject;
        this.timer = setTimeout(() => reject(new Error("timeout")), 60000);
        media.onerror = () => reject(new Error("media"));
        media.onloadedmetadata = resolve;
        media.src = url;
      });
      return media.duration;
    } finally {
      clearTimeout(this.timer);
      media.onerror = media.onloadedmetadata = null;
    }
  }
  async capture(start, seconds) {
    if (this.preview) return this.previewPassage(start,seconds);
    if (this.decoded) return this.decodedPassage(start, seconds);
    const ctx = this.context, media = this.media;
    const needed = Math.ceil(seconds * ctx.sampleRate);
    const sample = new Float32Array(needed);
    const processor = ctx.createScriptProcessor(4096, 1, 1);
    this.source.connect(processor);
    processor.connect(ctx.destination);
    try {
      await new Promise((resolve, reject) => {
        this.reject = reject;
        this.timer = setTimeout(() => reject(new Error("timeout")), 60000);
        let written = 0, playing = false;
        media.onerror = () => reject(new Error("media"));
        media.onended = () => written ? resolve() : reject(new Error("empty"));
        media.onplaying = () => { playing = true; };
        media.onwaiting = () => { playing = false; };
        processor.onaudioprocess = event => {
          if (!playing || media.seeking) return;
          const chunk = event.inputBuffer.getChannelData(0).subarray(0, needed-written);
          sample.set(chunk, written);
          written += chunk.length;
          if (written === needed) resolve();
        };
        media.currentTime = start;
        media.play().catch(reject);
      });
    } finally {
      clearTimeout(this.timer);
      media.onloadedmetadata = media.onerror = media.onplaying = media.onwaiting = media.onended = null;
      media.pause();
      processor.disconnect(); this.source.disconnect();
    }
    const offline = new OfflineAudioContext(1, Math.ceil(seconds*this.input.rate), this.input.rate);
    const buffer = offline.createBuffer(1, sample.length, ctx.sampleRate);
    buffer.copyToChannel(sample, 0);
    const source = offline.createBufferSource();
    source.buffer = buffer; source.connect(offline.destination); source.start();
    return (await offline.startRendering()).getChannelData(0);
  }
  async previewPassage(start,seconds) {
    const index=Math.round(start/this.preview.interval);
    const response=await fetch(this.preview.url+"&sample="+index,{signal:this.abort.signal});
    if (!response.ok) throw new Error("media");
    const pcm=new DataView(await response.arrayBuffer());
    if (!pcm.byteLength) throw new Error("empty");
    const samples=new Float32Array(Math.ceil(seconds*this.input.rate));
    for (let i=0;i<Math.min(samples.length,Math.floor(pcm.byteLength/2));i++) samples[i]=pcm.getInt16(i*2,true)/32768;
    return samples;
  }
  close() {
    this.stopped = true; this.abort.abort(); this.decoded = null;
    if (this.reject) this.reject(new Error("stopped"));
    if (this.media) { this.media.pause(); this.media.removeAttribute("src"); this.media.load(); }
    this.worker.terminate(); if (this.context) this.context.close();
  }
}
