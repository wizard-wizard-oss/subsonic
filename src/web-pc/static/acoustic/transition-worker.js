"use strict";
// Ce worker ne charge pas TensorFlow ni le modèle MusiCNN : il ne calcule que la transition.
const version=new URL(self.location.href).searchParams.get("v");
const script=name=>{
  const url=new URL(name,self.location.href);
  if (version) url.searchParams.set("v",version);
  return url.href;
};
importScripts(script("descriptors.js"),script("transition-maths.js"));
self.onmessage=({data})=>{
  try {self.postMessage(TransitionMath.prepare(data));}
  catch (_) {self.postMessage({status:"uncertain",transition:null});}
};
