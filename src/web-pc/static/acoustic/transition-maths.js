"use strict";
// Analyse locale des attaques, de la pulsation et des points d'entrée dans les extraits PCM.
const TransitionMath = (() => {
  const norm=values=>Math.sqrt(values.reduce((sum,value)=>sum+value*value,0));
  const cosine=(a,b)=>a.length===b.length ? a.reduce((sum,value,i)=>sum+value*b[i],0)/(norm(a)*norm(b)||1) : 0;
  const attacksOf=levels=>levels.slice(1).map((value,index)=>Math.max(0,value-levels[index]));

  function correlation(values,lag) {
    let cross=0,left=0,right=0;
    for (let i=lag;i<values.length;i++) {
      const a=values[i],b=values[i-lag];
      cross+=a*b;left+=a*a;right+=b*b;
    }
    return cross/(Math.sqrt(left*right)||1);
  }

  function phaseOf(attacks,rate,period,confidence,minimum) {
    let x=0,y=0,total=0;
    for (let i=0;i<attacks.length;i++) {
      const angle=2*Math.PI*(i+1)/(rate*period),value=attacks[i];
      x+=value*Math.cos(angle);y+=value*Math.sin(angle);total+=value;
    }
    const strength=Math.min(confidence,Math.hypot(x,y)/(total||1));
    const phase=((Math.atan2(y,x)/(2*Math.PI)+1)%1)*period;
    return strength>=minimum ? {period,phase,confidence:strength,bpm:60/period} : null;
  }

  function pulse(attacks,rate,policy) {
    if (!attacks.some(Boolean)) return null;
    const low=Math.max(1,Math.floor(60*rate/policy.maximumBpm));
    const high=Math.min(Math.ceil(60*rate/policy.minimumBpm),Math.floor(attacks.length/2));
    const scores=new Map();
    for (let lag=low-1;lag<=high+1;lag++) if (lag>0 && lag<attacks.length) scores.set(lag,correlation(attacks,lag));
    let best=0,confidence=0;
    for (let lag=low;lag<=high;lag++) {
      const score=scores.get(lag)||0;
      if (score>=Math.max(scores.get(lag-1)||0,scores.get(lag+1)||0) && score>confidence) {
        best=lag;confidence=score;
      }
    }
    if (!best || confidence<policy.pulseConfidence) return null;
    const left=scores.get(best-1)||0,right=scores.get(best+1)||0,curvature=left-2*confidence+right;
    const correction=curvature ? .5*(left-right)/curvature : 0;
    const period=(best+Math.max(-.5,Math.min(.5,correction)))/rate;
    return phaseOf(attacks,rate,period,confidence,policy.pulseConfidence);
  }

  function tempoRatio(source,target) {
    const ratio=source/target;
    return [ratio,ratio*2,ratio/2].reduce((best,value)=>Math.abs(Math.log(value))<Math.abs(Math.log(best)) ? value : best);
  }

  function pcmSamples(encoded) {
    const raw=atob(encoded),samples=new Float32Array(raw.length/2);
    for (let i=0;i<samples.length;i++) {
      const value=raw.charCodeAt(2*i) | (raw.charCodeAt(2*i+1)<<8);
      samples[i]=((value<<16)>>16)/32768;
    }
    return samples;
  }

  function windows(clip,policy,outgoing) {
    const samples=pcmSamples(clip.pcm),rate=policy.sampleRate;
    const frame=Math.min(samples.length,Math.round(policy.windowSeconds*rate)),last=samples.length-frame;
    const positions=new Set([last]);
    for (let i=0;i<last;i+=Math.max(1,Math.floor(frame/2))) positions.add(i);
    const ordered=[...positions].sort((a,b)=>outgoing ? b-a : a-b);
    return ordered.map(start=>{
      const {levels}=rmsLevels(samples.subarray(start,start+frame),rate,policy.envelopeRate);
      const attacks=attacksOf(levels);
      return {position:clip.position+start/rate,seconds:frame/rate,
        percussivity:Math.min(1,policy.attackScale*norm(attacks)/(norm(levels)||1)),
        pulse:pulse(attacks,policy.envelopeRate,policy)};
    });
  }

  function aligned(source,target,outro,intro,rate,policy) {
    const seconds=Math.min(policy.fadeSeconds,source.duration/3,target.duration/3),end=outro.position+outro.seconds;
    const desired=Math.min(source.duration,end)-seconds,origin=outro.position+outro.pulse.phase;
    const beat=origin+Math.round((desired-origin)/outro.pulse.period)*outro.pulse.period;
    if (beat<outro.position || beat>=end) return null;
    const available=Math.min(source.duration-beat,end-beat,seconds);
    const length=Math.floor((available+1e-6)/outro.pulse.period)*outro.pulse.period;
    if (length<seconds/2 || intro.position+intro.pulse.phase+length*rate>target.duration) return null;
    return {source:source.song,target:target.song,start:beat,seconds:length,offset:intro.position+intro.pulse.phase,
      rate,aligned:true,sourceDuration:source.duration,rateRampSeconds:policy.rateRampSeconds};
  }

  function suggestedEntry(reference,entries,policy,position) {
    if (!reference || !entries?.length) return undefined;
    const cost=entry=>(2-cosine(reference.vector,entry.vector)-cosine(reference.mel,entry.mel))/2+
      (Math.abs(reference.energy-entry.energy)+Math.abs(reference.periodicity-entry.periodicity))/2+
      policy.cueSkipWeight*entry.position/Math.max(1,entries[entries.length-1].position);
    const best=entries.reduce((first,entry)=>cost(entry)<cost(first)?entry:first);
    const current=entries.reduce((first,entry)=>Math.abs(entry.position-position)<Math.abs(first.position-position)?entry:first);
    return {position:best.position,improvement:cost(current)-cost(best)};
  }

  function prepare({source,target,policy,reference,entries}) {
    const guide=suggestedEntry(reference,entries,policy,target.cuePosition??target.position);
    const suggestedOffset=guide?.position;
    if (guide && guide.improvement>=policy.cueGuideImprovement) return {status:"uncertain",transition:null,suggestedOffset};
    const left=windows(source,policy,true),right=windows(target,policy,false);
    const rhythmic=window=>window.pulse && window.percussivity>=policy.percussiveGate;
    const from=left.filter(rhythmic),to=right.filter(rhythmic);
    let best=null,cost=Infinity;
    for (const outro of from) for (const intro of to) {
      const rate=tempoRatio(outro.pulse.bpm,intro.pulse.bpm);
      if (Math.abs(rate-1)>policy.maxBpmDelta) continue;
      const plan=aligned(source,target,outro,intro,rate,policy);
      const score=Math.abs(Math.log(rate))+policy.cueSkipWeight*((source.duration-outro.position-outro.seconds)/policy.windowSeconds+
        Math.abs(intro.position-(target.cuePosition??target.position))/policy.windowSeconds);
      if (plan && score<cost) {best=plan;cost=score;}
    }
    if (best) return {status:"aligned",transition:best,
      textureCompatible:cosine(source.signature || [],target.signature || [])>=policy.minimumSimilarity};
    const quiet=windows=>windows.some(window=>window.percussivity<policy.percussiveGate);
    if (quiet(left) || quiet(right)) return {status:"compatible",transition:null};
    if (from.length===left.length && to.length===right.length && from.length && to.length) {
      const seconds=Math.min(policy.softFadeSeconds,source.duration/3,target.duration/3);
      const offset=Math.min(target.cuePosition??target.position,Math.max(0,target.duration-seconds));
      return {status:"incompatible",transition:{source:source.song,target:target.song,start:source.duration-seconds,
        seconds,offset,rate:1,aligned:false,sourceDuration:source.duration,style:"soft"},suggestedOffset};
    }
    return {status:"uncertain",transition:null,suggestedOffset};
  }

  return {prepare};
})();
