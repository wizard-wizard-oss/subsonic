"""Affinage rythmique de deux courts passages, sur fichiers locaux autorisés."""
import base64
import math
import subprocess
import sys
import threading
from array import array
from dataclasses import dataclass
from pathlib import Path

from ..library.cache import TtlCache
from ..library.identifiers import item_id
from ..subsonic import SubsonicError
from ..tags.files import revision
from .details import ENVELOPE_RATE
from .entities import CueClip, CueGuide, CuePolicy, CuePreparation, CueRefinement
from .maths import AcousticMath, Pulse
from .mix_profiles import floats
from .presets import parameters_for
from .transitions import aligned_transition

PROBE_SECONDS = 12
EXTENDED_SECONDS = 30
LONG_PROBE_SECONDS = 60
LONG_TRACK_SECONDS = 480
MAX_CLIENT_ENTRY_SECONDS = 120
CUE_GUIDE_IMPROVEMENT = .15
SAMPLE_RATE = 8000
DECODE_TIMEOUT = 7
# Le format d'entrée est imposé : ni playlist, ni référence à un flux externe.
DEMUXERS = {".mp3":"mp3",".flac":"flac",".m4a":"mov",".ogg":"ogg",".opus":"ogg",
            ".wav":"wav",".aiff":"aiff"}


def pcm_envelope(raw):
    values=array("h")
    values.frombytes(raw)
    if sys.byteorder!="little":
        values.byteswap()
    block=SAMPLE_RATE//ENVELOPE_RATE
    return tuple(math.sqrt(sum(v*v for v in chunk)/len(chunk))/32768
                 for i in range(0,len(values),block) if (chunk:=values[i:i+block]))


def decode_pcm(path,start,seconds,sample_rate=SAMPLE_RATE):
    format_name=DEMUXERS.get(Path(path).suffix.lower())
    if not format_name:
        return b""
    command=["ffmpeg","-v","error","-nostdin","-threads","1","-filter_threads","1",
             "-protocol_whitelist","file,pipe","-f",format_name,"-ss",str(start),"-i",path,
             "-t",str(seconds),"-map","0:a:0","-vn","-sn","-dn","-ac","1","-ar",str(sample_rate),
             "-f","s16le","pipe:1"]
    try:
        result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              check=True,timeout=DECODE_TIMEOUT)
    except (OSError,subprocess.SubprocessError):
        return b""
    return result.stdout[:int(seconds*sample_rate)*2]


def decode_envelope(path,start,seconds):
    return pcm_envelope(decode_pcm(path,start,seconds))


@dataclass(frozen=True)
class RhythmWindow:
    position: float
    seconds: float
    pulse: Pulse | None
    percussivity: float


class CueAnalyzer:
    def __init__(self,repository,source,decoder=decode_envelope,pcm_decoder=decode_pcm):
        self.repo=repository
        self.source=source
        self.decoder=decoder
        self.pcm_decoder=pcm_decoder
        self.cache=TtlCache(600)
        # Une seule paire décodée simultanément pour laisser les ressources aux écoutes.
        self.busy=threading.Lock()

    def window(self,user,track,start,parameters):
        seconds=min(PROBE_SECONDS,track.duration-start)
        if seconds<=0:
            return None
        path=self.source.local_path(user,track.song)
        envelope=self.cache.get((path,revision(path),start,seconds),lambda:self.decoder(path,start,seconds))
        if not envelope:
            return None
        pulse=AcousticMath.pulse(envelope,ENVELOPE_RATE,parameters.minimum_bpm,parameters.maximum_bpm,
                                 parameters.pulse_confidence)
        return RhythmWindow(start,len(envelope)/ENVELOPE_RATE,pulse,
                            AcousticMath.percussivity(envelope,parameters.attack_scale))

    def pair(self,fields,client=False):
        source_id,target_id=item_id(fields.get("source")),item_id(fields.get("target"))
        offset=fields.get("offset",0)
        if type(offset) not in (int,float) or not 0<=offset<float("inf"):
            raise ValueError("offset")
        source,target=self.repo.mix_track(source_id),self.repo.mix_track(target_id)
        if not source or not target or min(source.duration,target.duration)<=0:
            return None
        parameters=parameters_for("progressive_tempo",source.genre)
        maximum=entry_limit(target) if client else min(parameters.max_intro_skip,target.duration/4)
        return source,target,min(offset,maximum),parameters

    def refine(self,user,fields):
        pair=self.pair(fields)
        if not pair or not self.busy.acquire(False):
            return CueRefinement()
        try:
            return CueRefinement(self.measure(user,*pair))
        except (SubsonicError,OSError):
            return CueRefinement()
        finally:
            self.busy.release()

    def prepare(self,user,fields):
        extended=fields.get("extended",False)
        if type(extended) is not bool:
            raise ValueError("extended")
        pair=self.pair(fields,client=True)
        if not pair:
            return CuePreparation()
        if not self.busy.acquire(False):
            return CuePreparation("busy")
        source,target,offset,parameters=pair
        try:
            seconds=probe_duration(source,target,extended,offset)
            outro=self.clip(user,source,max(0,source.duration-seconds),seconds)
            intro_start=max(0,offset-seconds/2) if extended else offset
            intro=self.clip(user,target,intro_start,seconds,offset)
            if not outro or not intro:
                return CuePreparation()
            policy=CuePolicy(SAMPLE_RATE,ENVELOPE_RATE,PROBE_SECONDS,parameters.minimum_bpm,parameters.maximum_bpm,
                             parameters.pulse_confidence,parameters.percussive_gate,parameters.attack_scale,
                             parameters.max_bpm_delta,parameters.fade_seconds,parameters.rate_ramp_seconds,
                             parameters.cue_skip_weight,parameters.minimum_similarity,CUE_GUIDE_IMPROVEMENT,parameters.soft_fade_seconds)
            if extended:
                return CuePreparation("ready",outro,intro,policy)
            reference,entries=self.guides(source,target)
            return CuePreparation("ready",outro,intro,policy,reference,entries)
        except (SubsonicError,OSError):
            return CuePreparation()
        finally:
            self.busy.release()

    def guides(self,source,target):
        reference=self.repo.cue_passages(source.song)
        entries=self.repo.cue_passages(target.song,entry_limit(target))
        return guide_of(reference[0]) if reference else None,tuple(guide_of(passage) for passage in entries)

    def clip(self,user,track,start,seconds,cue_position=None):
        length=min(seconds,track.duration-start)
        if length<=0:
            return None
        path=self.source.local_path(user,track.song)
        raw=self.pcm_decoder(path,start,length)[:int(length*SAMPLE_RATE)*2]
        if not raw or len(raw)%2:
            return None
        return CueClip(track.song,track.duration,start,base64.b64encode(raw).decode("ascii"),list(track.vector),
                       start if cue_position is None else cue_position)

    def measure(self,user,source,target,offset,parameters):
        outro=self.window(user,source,max(0,source.duration-PROBE_SECONDS),parameters)
        intro=self.window(user,target,offset,parameters)
        if not (outro and intro and outro.pulse and intro.pulse):
            return None
        if min(outro.percussivity,intro.percussivity)<parameters.percussive_gate:
            return None
        rate=AcousticMath.tempo_ratio(outro.pulse.bpm,intro.pulse.bpm,allow_octaves=True)
        if abs(rate-1)>parameters.max_bpm_delta:
            return None
        return aligned_transition(source,target,outro,intro,rate,parameters)


def entry_limit(target):
    return min(MAX_CLIENT_ENTRY_SECONDS,target.duration/4)


def guide_of(passage):
    energy,periodicity,_=floats(passage.features)
    return CueGuide(passage.position,floats(passage.embedding),floats(passage.mel_mean),energy,periodicity)


def probe_duration(source,target,extended,offset):
    if not extended:
        return PROBE_SECONDS
    return LONG_PROBE_SECONDS if offset>=EXTENDED_SECONDS or max(source.duration,target.duration)>=LONG_TRACK_SECONDS else EXTENDED_SECONDS
