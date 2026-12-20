"""Plans de transition entre deux pistes et points d'entrée musicaux."""
from .entities import MixTransition
from .maths import AcousticMath


def transition_plan(source, target, parameters):
    duration = source.track.duration
    seconds = min(parameters.fade_seconds, duration/3, target.track.duration/3)
    start = duration-seconds
    outro=source.outro
    entries=target.entries or ((target.intro,) if target.intro else ())
    entry=min(entries,key=lambda item: cue_cost(outro,target,item,parameters)) if entries else None
    simple = MixTransition(source.track.song,target.track.song,seconds,start,entry.position if entry else 0.,
                           sourceDuration=duration)
    if not (outro and outro.pulse and entries):
        return simple
    if outro.percussivity<parameters.percussive_gate:
        return simple
    compatible=[]
    rhythmic_entries=[entry for entry in entries if entry.pulse and entry.percussivity>=parameters.percussive_gate]
    for entry in rhythmic_entries:
        rate=AcousticMath.tempo_ratio(outro.pulse.bpm,entry.pulse.bpm,allow_octaves=True)
        if abs(rate-1)<=parameters.max_bpm_delta:
            cost=cue_cost(outro,target,entry,parameters)
            compatible.append((cost,entry.position,entry,rate))
    if not compatible:
        if len(rhythmic_entries)==len(entries):
            length=min(parameters.soft_fade_seconds,duration/3,target.track.duration/3)
            return MixTransition(source.track.song,target.track.song,length,duration-length,
                                 entry.position if entry else 0.,sourceDuration=duration,style="soft")
        return simple
    _,_,intro,rate=min(compatible,key=lambda item:item[:2])
    return aligned_transition(source.track,target.track,outro,intro,rate,parameters) or simple


def aligned_transition(source,target,outro,intro,rate,parameters):
    duration=source.duration
    seconds=min(parameters.fade_seconds,duration/3,target.duration/3)
    start=duration-seconds
    # Calage sur une attaque réellement échantillonnée, près du fondu souhaité.
    origin = outro.position+outro.pulse.phase
    beat = origin+round((start-origin)/outro.pulse.period)*outro.pulse.period
    if not outro.position <= beat < min(duration, outro.position+outro.seconds):
        return None
    length = min(duration-beat, seconds, (outro.position+outro.seconds)-beat)
    if length < seconds/2:
        return None
    return MixTransition(source.song,target.song,length,beat,intro.position+intro.pulse.phase,rate,True,
                         duration,parameters.rate_ramp_seconds)


def cue_cost(outro,target,entry,parameters):
    distance=AcousticMath.distance(outro.vector,entry.vector) if outro else 0.
    energy=abs(entry.energy-target.energy) if target.energy is not None else 0.
    return distance+parameters.energy_weight*energy+parameters.cue_skip_weight*entry.position/max(1.,parameters.max_intro_skip)


