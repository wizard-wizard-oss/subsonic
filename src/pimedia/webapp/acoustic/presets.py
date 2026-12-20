"""Recettes internes et orchestration des mix acoustiques."""
from collections import defaultdict
import heapq
from dataclasses import dataclass, replace

from ...shared.text import normalize
from ..mixes import MixError
from ..subsonic import SubsonicError
from .entities import PresetMatches
from .maths import AcousticMath
from .mix_profiles import TrackSound
from .mixer import MIX_SIZE, genre_score
from .selection import (ENDPOINT_WINDOW, eligible, genre_family, keeps_mood, minimum_gain, select_progressive, select_transgenre,
                        shortlist_candidates, transition_distance)
from .sound_style import dominant_family
from .transitions import transition_plan


@dataclass(frozen=True)
class MixPreset:
    minimum_similarity: float = .78
    max_step_distance: float = .32
    endpoint_window: float = ENDPOINT_WINDOW
    texture_weight: float = 4.
    repetition_weight: float = 2.
    bass_weight: float = 2.
    periodicity_weight: float = 2.
    energy_weight: float = 1.
    spectrum_weight: float = 2.
    harmony_weight: float = .5
    mood_weight: float = 1.
    brightness_weight: float = 2.
    mood_tolerance: float = .30
    brightness_tolerance: float = .17
    spectrum_tolerance: float = .16
    family_confidence: float = .25
    family_margin: float = .10
    vocal_tolerance: float = .35
    construction_weight: float = 1.
    transition_weight: float = 2.
    rhythm_transition_weight: float = 2.
    genre_weight: float = .65
    genre_gradient_steps: int = 6
    energy_gradient_weight: float = 2.5
    progression_weight: float = 2.5
    progression_curve: float = .75
    intensity_weights: tuple = (.55,.25,.12,.08)
    intensity_quantile: float = .65
    min_intensity_step: float = .006
    min_tempo_step: float = .35
    min_intensity_gain: float = .08
    min_tempo_gain: float = 6.
    tempo_window: float = 10.
    tempo_window_weight: float = 1.5
    bass_fraction: float = .25
    minimum_bpm: float = 75.
    maximum_bpm: float = 175.
    pulse_confidence: float = .4
    tempo_stability: float = .08
    percussive_gate: float = .4
    attack_scale: float = 3.
    max_bpm_delta: float = .06
    max_intro_skip: float = 30.
    cue_skip_weight: float = .08
    fade_seconds: float = 4.
    soft_fade_seconds: float = 2.5
    rate_ramp_seconds: float = 8.
    shortlist: int = 240
    artist_candidates: int = 3
    beam_width: int = 6
    partial_penalty: float = .15
    detailed_candidate_bonus: float = .04
    genre_reserve: float = .5
    page_size: int = 500
    maximum_tracks: int = MIX_SIZE
    reserve_tracks: int = 24
    target_seconds: int = 0
    min_seconds: int = 0
    max_seconds: int = 0
    progression: str | None = None


PROGRESSIVE_DURATION = {"target_seconds":90*60,"min_seconds":75*60,"max_seconds":120*60,"maximum_tracks":60}
PROGRESSIVE_SOUND = {"minimum_similarity":.84,"max_step_distance":.24,"mood_weight":3.,
                     "mood_tolerance":.20,"brightness_tolerance":.13}


PRESETS = {
    "transgenre": MixPreset(),
    "progressive_tempo": MixPreset(transition_weight=3.,progression="bpm",**PROGRESSIVE_SOUND,**PROGRESSIVE_DURATION),
    "ascending_energy": MixPreset(progression="intensity",**PROGRESSIVE_SOUND,**PROGRESSIVE_DURATION),
}

# Hypothèses initiales, ajustables par les écoutes effectuées sur le corpus.
STYLE_OVERRIDES = {
    "electronic": {"periodicity_weight": 3., "energy_gradient_weight": 2.5},
    "soul": {"bass_weight": 2.5, "repetition_weight": 2.5},
    "hiphop": {"periodicity_weight": 2.5, "bass_weight": 2.5},
}


def parameters_for(preset, genre):
    parameters=PRESETS[preset]
    return parameters if parameters.progression else style_parameters(parameters,genre_family(genre))


def style_parameters(parameters,family):
    return replace(parameters,**STYLE_OVERRIDES.get(family,{}))


class PresetMixer:
    def __init__(self, repository, library):
        self.repo = repository
        self.library = library

    def candidates(self, seed, parameters, pending=False):
        after = ""
        while rows := self.repo.mix_tracks(after, parameters.page_size):
            for candidate in rows:
                if eligible(seed, candidate, parameters,pending):
                    similarity = AcousticMath.cosine(seed.vector, candidate.vector)
                    if similarity >= parameters.minimum_similarity:
                        yield similarity, candidate
            after = rows[-1].song

    def profiles(self, seed, parameters):
        shortlist = shortlist_candidates(seed,self.candidates(seed, parameters),parameters)
        tracks = [seed, *(track for _, track in shortlist)]
        return self.measure_tracks(tracks,parameters)

    def measure_tracks(self,tracks,parameters):
        passages = defaultdict(list)
        for row in self.repo.mix_passages([track.song for track in tracks]):
            passages[row.song].append(row.detail)
        return [TrackSound.measure(track, passages[track.song], parameters) for track in tracks]

    def reserve(self,seed,parameters,selected):
        excluded={item.track.artist for item in selected if item.track.artist}
        best={}
        for similarity,track in self.candidates(seed,parameters,pending=True):
            if track.artist and track.artist in excluded:
                continue
            key=track.artist or track.song
            entry=(similarity,track.song)
            if key not in best or entry>best[key]:
                best[key]=entry
        return [song for _,song in heapq.nlargest(parameters.reserve_tracks,best.values())]

    def build(self, user, reference, seed, parameters, include_reference=True):
        if parameters.progression and not seed.has_passages:
            key="acoustic.mix_tempo_pending" if parameters.progression=="bpm" else "acoustic.mix_energy_pending"
            raise MixError(key)
        profile, *candidates = self.profiles(seed, parameters)
        if parameters.progression:
            family=dominant_family(profile.tags,parameters.family_confidence,parameters.family_margin)
            parameters=style_parameters(parameters,family)
        try:
            ordered = (select_progressive(profile,candidates,parameters,include_reference) if parameters.progression
                       else select_transgenre(profile, candidates, parameters))
        except MixError as error:
            if str(error)!="acoustic.mix_progression_limited":
                raise
            reserve=self.reserve(seed,parameters,[profile])
            if not reserve:
                raise
            songs=[reference] if include_reference else []
            return PresetMatches(songs,True,[],[] if seed.detail_complete or not include_reference else [seed.song],reserve)
        songs, selected = [reference], [profile]
        artists = {normalize(reference.get("artist")) or seed.artist}
        seconds=(reference.get("duration") or seed.duration) if include_reference else 0
        for candidate in ordered:
            if transition_distance(selected[-1],candidate,parameters.endpoint_window)>parameters.max_step_distance:
                continue
            if parameters.progression and not keeps_mood(selected[-1],candidate,parameters):
                continue
            try:
                song = self.library.song(user, candidate.track.song)
            except SubsonicError:
                continue
            duration=song.get("duration") or candidate.track.duration
            if parameters.max_seconds and seconds+duration>parameters.max_seconds:
                continue
            artist=normalize(song.get("artist")) or candidate.track.artist
            if artist and artist in artists:
                continue
            artists.add(artist)
            songs.append(song)
            selected.append(candidate)
            seconds+=duration
            if len(songs) >= parameters.maximum_tracks:
                break
        reserve=self.reserve(seed,parameters,selected) if parameters.progression and seconds<parameters.target_seconds else []
        if len(songs) == 1 and not reserve:
            raise MixError("mix.empty")
        if parameters.progression:
            axis=parameters.progression
            if getattr(selected[-1],axis)-getattr(profile,axis)<minimum_gain(parameters) and not reserve:
                raise MixError("acoustic.mix_progression_limited")
        if not parameters.progression and not any(genre_score(seed.genre, item.track.genre) == 0 for item in selected[1:]):
            raise MixError("mix.empty")
        incomplete = not all(item.detailed and item.track.detail_complete for item in selected)
        if not include_reference:
            songs, selected = songs[1:], selected[1:]
        transitions = [transition_plan(a,b,parameters) for a,b in zip(selected,selected[1:])
                       if min(a.track.duration,b.track.duration)>0]
        partial = (incomplete or (not parameters.progression and not seed.genre) or
                   (bool(parameters.target_seconds) and seconds<parameters.min_seconds) or
                   (bool(parameters.progression) and any(getattr(item, parameters.progression) is None
                                                         for item in candidates)) or
                   (not all(item.aligned for item in transitions)))
        return PresetMatches(songs, partial, transitions,
                             [item.track.song for item in selected if not item.track.detail_complete],reserve)

    def extend(self,user,seed,parameters,candidate_id,existing,seconds,protected):
        empty=PresetMatches([],True,[])
        if candidate_id in existing or len(existing)>=parameters.maximum_tracks or seconds>=parameters.max_seconds:
            return empty
        tracks=[self.repo.mix_track(song) for song in existing]
        candidate=self.repo.mix_track(candidate_id)
        if not candidate or not all(tracks) or not eligible(seed,candidate,parameters):
            return empty
        artists={item.artist for item in tracks if item.artist}
        if candidate.artist and candidate.artist in artists:
            return empty
        reference,target,*upcoming=self.measure_tracks([seed,candidate,*tracks[protected:]],parameters)
        slot=self.insertion_slot(reference,target,upcoming,parameters)
        if slot is None:
            return empty
        song=self.library.song(user,candidate.song)
        if seconds+(song.get("duration") or candidate.duration)>parameters.max_seconds or normalize(song.get("artist")) in artists:
            return empty
        index=protected+slot+1
        plans=[transition_plan(upcoming[slot],target,parameters)]
        if slot+1<len(upcoming):
            plans.append(transition_plan(target,upcoming[slot+1],parameters))
        return PresetMatches([song],True,plans,[] if candidate.detail_complete else [candidate.song],insertAt=index)

    def insertion_slot(self,reference,target,upcoming,parameters):
        slots=[]
        for index,left in enumerate(upcoming):
            if not self.can_extend(reference,left,target,parameters):
                continue
            cost=transition_distance(left,target,parameters.endpoint_window)
            if index+1<len(upcoming):
                right=upcoming[index+1]
                if not self.can_extend(reference,target,right,parameters):
                    continue
                cost+=transition_distance(target,right,parameters.endpoint_window)-transition_distance(left,right,parameters.endpoint_window)
            slots.append((cost,index))
        return min(slots)[1] if slots else None

    @staticmethod
    def can_extend(reference,tail,target,parameters):
        axis=parameters.progression
        current,value=getattr(tail,axis),getattr(target,axis)
        step=parameters.min_tempo_step if axis=="bpm" else parameters.min_intensity_step
        return (current is not None and value is not None and value>=current+step and
                AcousticMath.cosine(reference.track.vector,target.track.vector)>=parameters.minimum_similarity and
                keeps_mood(reference,target,parameters) and keeps_mood(tail,target,parameters) and
                transition_distance(tail,target,parameters.endpoint_window)<=parameters.max_step_distance)
