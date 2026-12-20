"""Profils mesurés à partir des passages déjà enregistrés, sans relire l'audio."""
import json
import struct
from dataclasses import dataclass
from statistics import mean, median

from .details import ENVELOPE_RATE, TAG_LABELS
from .entities import MixTrack
from .maths import AcousticMath, Pulse


def floats(blob):
    return tuple(value[0] for value in struct.iter_unpack("<f", blob))


# Le modèle fournit des probabilités d'étiquettes, utilisables comme proxys d'ambiance.
MOOD_TAGS = ("chillout", "Mellow", "chill", "ambient", "experimental", "instrumental",
             "beautiful", "party", "sad", "happy")


def mean_distribution(values):
    normalized = [AcousticMath.distribution(value) for value in values if any(value)]
    return tuple(map(mean,zip(*normalized))) if normalized else ()


@dataclass(frozen=True)
class SoundPassage:
    position: int
    seconds: int
    vector: tuple
    mel: tuple
    energy: float
    periodicity: float
    percussivity: float
    pulse: Pulse | None
    chroma: tuple
    mood: tuple
    tags: tuple = ()

    @classmethod
    def measure(cls, passage, parameters):
        energy, periodicity, _ = floats(passage.features)
        envelope = floats(passage.envelope)
        pulse = AcousticMath.pulse(envelope, ENVELOPE_RATE,
                                   parameters.minimum_bpm, parameters.maximum_bpm,
                                   parameters.pulse_confidence)
        tags = floats(passage.tags)
        return cls(passage.position, passage.seconds, floats(passage.embedding),
                   floats(passage.mel_mean), energy, periodicity,
                   AcousticMath.percussivity(envelope, parameters.attack_scale), pulse,
                   floats(passage.chroma), tuple(tags[TAG_LABELS.index(tag)] for tag in MOOD_TAGS),tags)


@dataclass(frozen=True)
class TrackSound:
    track: MixTrack
    intro: SoundPassage | None = None
    outro: SoundPassage | None = None
    repetition: float | None = None
    bass: float | None = None
    periodicity: float | None = None
    energy: float | None = None
    bpm: float | None = None
    spectrum: tuple = ()
    chroma: tuple = ()
    mood: tuple = ()
    flux: float | None = None
    entropy: float | None = None
    evolution: tuple = ()
    intensity: float | None = None
    entries: tuple[SoundPassage, ...] = ()
    brightness: float | None = None
    tags: tuple = ()

    @classmethod
    def measure(cls, track, details, parameters):
        passages = [SoundPassage.measure(detail, parameters) for detail in details]
        if not passages:
            return cls(track)
        repeat = cls.repetition_of(track, passages)
        spectrum = mean_distribution([p.mel for p in passages])
        intensity = AcousticMath.quantile([AcousticMath.intensity(
            p.energy,p.percussivity,AcousticMath.low_band_share(p.mel,parameters.bass_fraction),
            AcousticMath.spectral_entropy(p.mel),parameters.intensity_weights) for p in passages],
            parameters.intensity_quantile)
        entries = tuple(p for p in passages if p.position<=min(track.duration/4,parameters.max_intro_skip))
        return cls(track, passages[0], passages[-1], repeat,
                   mean(AcousticMath.low_band_share(p.mel, parameters.bass_fraction) for p in passages),
                   mean(p.periodicity for p in passages), mean(p.energy for p in passages),
                   cls.tempo_of(passages, parameters.tempo_stability), spectrum,
                   mean_distribution([p.chroma for p in passages]), mean_distribution([p.mood for p in passages]),
                   AcousticMath.spectral_flux([p.mel for p in passages]) if len(passages)>1 else None,
                   AcousticMath.spectral_entropy(spectrum) if spectrum else None,
                   tuple((p.energy,p.periodicity) for p in passages),intensity,entries,
                   AcousticMath.spectral_centroid(spectrum) if spectrum else None,
                   tuple(map(mean,zip(*(p.tags for p in passages)))))

    @staticmethod
    def repetition_of(track, passages):
        if track.construction:
            structure = json.loads(track.construction)
            if structure:
                return structure[0]
        similarities = [AcousticMath.cosine(a.vector, b.vector) for a, b in zip(passages, passages[1:])]
        return mean(similarities) if similarities else None

    @staticmethod
    def tempo_of(passages, tolerance):
        tempos = [p.pulse.bpm for p in passages if p.pulse]
        if not tempos:
            return None
        # Une mesure isolée ou à demi/double tempo ne doit pas faire perdre le consensus.
        groups=[]
        for pivot in tempos:
            adjusted=[min((value/2,value,value*2),key=lambda bpm:abs(bpm/pivot-1)) for value in tempos]
            close=[value for value in adjusted if abs(value/pivot-1)<=tolerance]
            native=sum(abs(value/pivot-1)<=tolerance for value in tempos)
            groups.append((len(close),native,close))
        count,_,close=max(groups,key=lambda group:group[:2])
        return median(close) if count>len(tempos)/2 else None

    @property
    def detailed(self):
        return self.intro is not None and self.repetition is not None
