"""Sélection de candidats et recherche de chemins acoustiques bornés."""
import heapq
from collections import defaultdict
from functools import lru_cache
from statistics import median

from ..mixes import MixError
from ..personal_home.families import family_of
from .maths import AcousticMath
from .mix_paths import MixPath
from .mixer import genre_score
from .sound_style import dominant_family, vocal_strength

ENDPOINT_WINDOW = 12.


@lru_cache(maxsize=2048)
def genre_family(genre):
    return family_of(genre)


def eligible(seed, candidate, parameters, pending=False):
    if seed.song == candidate.song or (seed.artist and seed.artist == candidate.artist):
        return False
    if parameters.progression:
        return not candidate.has_passages if pending else candidate.has_passages
    if not candidate.genre or seed.genre == candidate.genre:
        return False
    return True


def candidate_order(item, parameters):
    similarity, track = item
    return (track.has_passages, similarity, track.song) if parameters.progression else (
        similarity + (parameters.detailed_candidate_bonus if track.has_passages else 0), track.song)


def shortlist_candidates(seed, candidates, parameters):
    # Chaque artiste peut proposer plusieurs trajectoires, sans monopoliser les places du réservoir.
    by_artist = defaultdict(list)
    for candidate in candidates:
        track = candidate[1]
        artist = (bool(track.artist),track.artist or track.song)
        heap = by_artist[artist]
        entry = (candidate_order(candidate,parameters), candidate)
        if len(heap) < parameters.artist_candidates:
            heapq.heappush(heap,entry)
        else:
            heapq.heappushpop(heap,entry)
    pool = [item[1] for artist in by_artist.values() for item in artist]
    key = lambda item: candidate_order(item,parameters)
    if parameters.progression:
        return heapq.nlargest(parameters.shortlist,pool,key=key)
    reserve = max(1,round(parameters.shortlist*parameters.genre_reserve))
    cross = heapq.nlargest(reserve,(item for item in pool if genre_score(seed.genre,item[1].genre)==0),key=key)
    chosen = {item[1].song for item in cross}
    return cross+heapq.nlargest(parameters.shortlist-len(cross),
                                (item for item in pool if item[1].song not in chosen),key=key)


def reference_distance(seed, candidate, parameters):
    measures = [(AcousticMath.distance(seed.track.vector, candidate.track.vector), parameters.texture_weight)]
    for axis, weight in (("repetition", parameters.repetition_weight), ("bass", parameters.bass_weight),
                         ("periodicity", parameters.periodicity_weight), ("energy", parameters.energy_weight),
                         ("flux", parameters.construction_weight), ("entropy", parameters.spectrum_weight),
                         ("brightness",parameters.brightness_weight)):
        origin, value = getattr(seed, axis), getattr(candidate, axis)
        if origin is not None and value is not None:
            # L'importance des caractéristiques marquées s'adapte au morceau de départ.
            measures.append((abs(origin-value), weight*(.5+origin)))
    for axis, weight, distance in (
            ("spectrum", parameters.spectrum_weight, AcousticMath.wasserstein),
            ("chroma", parameters.harmony_weight, AcousticMath.distance),
            ("mood", parameters.mood_weight, AcousticMath.jensen_shannon)):
        origin, value = getattr(seed,axis),getattr(candidate,axis)
        if origin and value:
            measures.append((distance(origin,value),weight))
    if seed.evolution and candidate.evolution:
        evolution = AcousticMath.sequence_distance(seed.evolution,candidate.evolution,
                                                   lambda a,b: (abs(a[0]-b[0])+abs(a[1]-b[1]))/2)
        measures.append((evolution,parameters.construction_weight))
    return sum(distance*weight for distance, weight in measures)/sum(weight for _, weight in measures)


def transition_distance(source,target,window=ENDPOINT_WINDOW):
    global_distance=AcousticMath.distance(source.track.vector,target.track.vector)
    if window>0 and source.outro and target.intro:
        gap=max(0.,source.track.duration-source.outro.position-source.outro.seconds)+target.intro.position
        confidence=max(0.,1-gap/window)
        local=(AcousticMath.distance(source.outro.vector,target.intro.vector)+
               AcousticMath.distance(source.outro.mel,target.intro.mel))/2
        return confidence*local+(1-confidence)*global_distance
    return global_distance


def select_transgenre(seed, candidates, parameters):
    costs = PathCosts(seed,candidates,parameters)
    paths = [MixPath.start(seed)]
    best = None
    for step in range(parameters.maximum_tracks-1):
        target = min(1.,(step+1)/parameters.genre_gradient_steps)
        extensions = [new for path in paths for new in transgenre_extensions(path,candidates,costs,target)]
        if not extensions:
            break
        # Garder des trajectoires qui ont franchi un genre et d'autres qui cherchent encore un pont.
        crossed = heapq.nsmallest(parameters.beam_width,(p for p in extensions if p.crossed),key=lambda p:p.rank)
        waiting = heapq.nsmallest(parameters.beam_width,(p for p in extensions if not p.crossed),key=lambda p:p.rank)
        paths = crossed+waiting
        if crossed:
            best = crossed[0]
    return iter(best.items[1:] if best else ())


class PathCosts:
    def __init__(self,seed,candidates,parameters):
        self.parameters=parameters
        self.reference={item.track.song:reference_distance(seed,item,parameters) for item in candidates}
        self.genre={item.track.song:1-genre_score(seed.track.genre,item.track.genre) for item in candidates}
        self.transitions={}
        self.rhythms={}

    def step(self,source,target):
        key=(source.track.song,target.track.song)
        if key not in self.transitions:
            self.transitions[key]=transition_distance(source,target,self.parameters.endpoint_window)
        return self.transitions[key]

    def local(self,path,item):
        key=(path.last.track.song,item.track.song)
        if key not in self.rhythms:
            self.rhythms[key]=rhythm_transition_penalty(path.last,item,self.parameters)
        return (self.reference[item.track.song]+self.parameters.transition_weight*self.step(path.last,item)+
                self.parameters.rhythm_transition_weight*self.rhythms[key]+
                (0 if item.detailed else self.parameters.partial_penalty))


def transgenre_extensions(path,candidates,costs,target):
    parameters=costs.parameters
    for item in candidates:
        genre=costs.genre[item.track.song]
        if not path.accepts(item) or (path.crossed and genre<1):
            continue
        if costs.step(path.last,item)>parameters.max_step_distance:
            continue
        cost=costs.local(path,item)+parameters.genre_weight*abs(genre-target)
        yield path.extend(item,cost,genre==1)


def select_progressive(seed,candidates,parameters,include_reference=True):
    axis = parameters.progression
    origin = getattr(seed, axis)
    if origin is None:
        raise MixError("acoustic.mix_tempo_pending" if axis == "bpm" else "acoustic.mix_energy_pending")
    minimum_step=parameters.min_tempo_step if axis=="bpm" else parameters.min_intensity_step
    remaining = sorted((item for item in candidates if getattr(item, axis) is not None and
                        getattr(item, axis) >= origin+minimum_step and keeps_mood(seed,item,parameters)),
                       key=lambda item:(getattr(item,axis),item.track.song))
    gain=minimum_gain(parameters)
    if not remaining or getattr(remaining[-1],axis)-origin<gain:
        raise MixError("acoustic.mix_progression_limited")
    goal=getattr(remaining[-1],axis)
    target,maximum,minimum,count=progressive_duration(seed,remaining,parameters,include_reference)
    minimum_step=min(minimum_step,(goal-origin)/count)
    intensity_goal = max((item.intensity for item in remaining if item.intensity is not None), default=seed.intensity)
    paths=[MixPath.start(seed)]
    costs=PathCosts(seed,remaining,parameters)
    for step in range(count):
        band = remaining[step*len(remaining)//count:(step+1)*len(remaining)//count]
        fraction=(step+1)/count
        elapsed=seed.track.duration+(target-seed.track.duration)*fraction
        extensions=[path.extend(item,costs.local(path,item)+progressive_cost(
            seed,path.last,item,parameters,goal,intensity_goal,
            min(1.,(path.seconds+item.track.duration-seed.track.duration)/max(1.,target-seed.track.duration))))
            for path in paths for item in band
            if path.accepts(item) and costs.step(path.last,item)<=parameters.max_step_distance and
            keeps_mood(path.last,item,parameters) and
            getattr(item,axis)>=getattr(path.last,axis)+minimum_step and
            path.seconds+item.track.duration<=maximum]
        paths=heapq.nsmallest(parameters.beam_width,paths+extensions,
                              key=lambda p:(-len(p.items),p.cost+abs(p.seconds-elapsed)/max(1,target),p.rank))
    qualified=[path for path in paths if getattr(path.last,axis)-origin>=gain]
    if not qualified:
        raise MixError("acoustic.mix_progression_limited")
    best=min(qualified,key=lambda p:(not minimum<=p.seconds<=maximum,abs(p.seconds-target),p.rank))
    return iter(best.items[1:])


def minimum_gain(parameters):
    return parameters.min_tempo_gain if parameters.progression=="bpm" else parameters.min_intensity_gain


def progressive_duration(seed,candidates,parameters,include_reference):
    extra=0 if include_reference else seed.track.duration
    maximum=parameters.max_seconds+extra if parameters.max_seconds else float("inf")
    minimum=parameters.min_seconds+extra if parameters.min_seconds else 0
    lengths_by_artist={}
    for item in candidates:
        identity=(bool(item.track.artist),item.track.artist or item.track.song)
        lengths_by_artist[identity]=max(lengths_by_artist.get(identity,0),item.track.duration)
    available=seed.track.duration+sum(lengths_by_artist.values())
    target=min(maximum,max(parameters.target_seconds+extra,available))
    lengths=[item.track.duration for item in candidates if item.track.duration>0]
    typical=median(lengths) if lengths else 0
    count=max(1,round((target-seed.track.duration)/typical)) if typical and target else parameters.maximum_tracks-1
    return target,maximum,minimum,min(parameters.maximum_tracks-1,len(candidates),count)


def keeps_mood(seed,item,parameters):
    seed_family=dominant_family(seed.tags,parameters.family_confidence,parameters.family_margin)
    item_family=dominant_family(item.tags,parameters.family_confidence,parameters.family_margin)
    if seed_family and item_family and seed_family!=item_family:
        return False
    origin,vocal=vocal_strength(seed.tags),vocal_strength(item.tags)
    if origin is not None and vocal is not None and abs(origin-vocal)>parameters.vocal_tolerance:
        return False
    if seed.spectrum and item.spectrum and AcousticMath.wasserstein(seed.spectrum,item.spectrum)>parameters.spectrum_tolerance:
        return False
    if seed.brightness is not None and item.brightness is not None:
        if abs(seed.brightness-item.brightness)>parameters.brightness_tolerance:
            return False
    return not (seed.mood and item.mood and
                AcousticMath.jensen_shannon(seed.mood,item.mood)>parameters.mood_tolerance)


def progressive_cost(seed, current, item, parameters, goal, intensity_goal, fraction):
    axis=parameters.progression
    origin=getattr(seed,axis)
    fraction=fraction**parameters.progression_curve
    target=origin+(goal-origin)*fraction
    cost=parameters.progression_weight*abs(getattr(item,axis)-target)/(goal-origin or 1)
    if axis!="bpm":
        if parameters.tempo_window>0 and seed.bpm is not None and item.bpm is not None:
            delta=min(abs(seed.bpm-bpm) for bpm in (item.bpm/2,item.bpm,item.bpm*2))
            cost+=parameters.tempo_window_weight*max(0.,delta-parameters.tempo_window)/parameters.tempo_window
        return cost
    if any(value is None for value in (seed.intensity,current.intensity,item.intensity,intensity_goal)):
        return cost
    intensity_target=seed.intensity+(max(seed.intensity,intensity_goal)-seed.intensity)*fraction
    return cost+parameters.energy_gradient_weight*(abs(item.intensity-intensity_target)+
                                                   AcousticMath.direction_penalty(current.intensity,item.intensity))


def rhythm_transition_penalty(source,target,parameters):
    outro=source.outro
    entries=target.entries or ((target.intro,) if target.intro else ())
    if not outro or not outro.pulse or outro.percussivity<parameters.percussive_gate:
        return 0.
    rhythmic=[entry for entry in entries if entry.pulse and entry.percussivity>=parameters.percussive_gate]
    if not rhythmic or len(rhythmic)<len(entries):
        return 0.
    gap=min(abs(AcousticMath.tempo_ratio(outro.pulse.bpm,entry.pulse.bpm,allow_octaves=True)-1)
            for entry in rhythmic)
    return max(0.,gap-parameters.max_bpm_delta)


