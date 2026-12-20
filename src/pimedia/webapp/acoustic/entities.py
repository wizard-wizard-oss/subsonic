from dataclasses import asdict, dataclass, field
from .details import PassageDetails


@dataclass
class Job:
    song: str
    token: str
    passage: int = 0
    duration: int = 0

    def to_api(self):
        return asdict(self)


@dataclass
class InventoryCounts:
    done: int
    known: int
    failed: int
    legacy: int
    usable: int
    analysed: int
    enrichment: int
    detailed: int


@dataclass(frozen=True)
class AcousticProfile:
    song: str
    vector: bytes
    genre: str
    construction: str | None
    artist: str = ""


@dataclass(frozen=True)
class Checkpoint:
    duration: int
    accumulated: bytes | None
    structure_state: str | None


@dataclass(frozen=True)
class PendingTrack:
    song: str
    plays: int
    passage: int
    duration: int
    token: str | None


@dataclass(frozen=True)
class ContributionTotals:
    count: int
    tracks: int
    passages: int
    unidentified: int


@dataclass(frozen=True)
class ContributionLeader:
    name: str
    tracks: int


@dataclass(frozen=True)
class Coverage:
    total: int
    initial: int
    detailed: int
    leaders: list[ContributionLeader]

    def to_api(self):
        return asdict(self)


@dataclass(frozen=True)
class HistoricalPassages:
    song: str
    inventory_plays: int
    legacy_passages: int
    prior_passages: int
    detailed_passages: int


@dataclass(frozen=True)
class StorageStatus:
    freeBytes: int
    totalBytes: int
    databaseBytes: int
    minimumFreeBytes: int
    paused: bool


@dataclass
class Progress:
    done: int
    total: int
    failed: int
    scanning: bool
    known: int = 0
    remainingSeconds: int | None = None
    legacy: int = 0
    usable: int = 0
    analysed: int = 0
    remaining: int = 0
    enrichment: int = 0
    unanalysed: int = 0
    detailed: int = 0
    storage: StorageStatus | None = None

    def to_api(self):
        return asdict(self)


@dataclass
class Assignment:
    status: str
    job: Job | None = None
    previewPassages: int | None = None

    def to_api(self):
        from .sampling import FAST_BYTES, FAST_DURATION, MODEL_SAMPLE_RATE, interval_for, SECONDS
        value={"status": self.status, "job": self.job.to_api() if self.job else None,
               "interval": interval_for(self.job.duration if self.job else 0), "seconds": SECONDS, "fastBytes": FAST_BYTES, "fastDuration": FAST_DURATION}
        if self.previewPassages is not None:
            value["previewPassages"]=self.previewPassages
            value["previewSampleRate"]=MODEL_SAMPLE_RATE
        return value


@dataclass
class Matches:
    songs: list
    partial: bool = False

    def to_api(self):
        return {"songs": self.songs, "partial": self.partial}


@dataclass(frozen=True)
class QueueEntry:
    title: str
    artist: str
    plays: int
    passage: int
    total: int


@dataclass
class QueuePage:
    songs: list[QueueEntry]
    more: bool

    def to_api(self):
        return asdict(self)


@dataclass
class Pair:
    songs: list
    similarity: float
    differentGenre: bool


@dataclass
class Pairs:
    pairs: list[Pair]

    def to_api(self):
        return asdict(self)

@dataclass
class MixConfiguration:
    weights: dict
    maximum: int
    presets: list[str]

    def to_api(self):
        return asdict(self)


@dataclass(frozen=True)
class MixTrack:
    song: str
    vector: bytes
    genre: str
    artist: str
    duration: int
    construction: str | None
    has_passages: bool = False
    detail_complete: bool = False


@dataclass(frozen=True)
class MixPassage:
    song: str
    detail: PassageDetails


@dataclass(frozen=True)
class MixTransition:
    source: str
    target: str
    seconds: float
    start: float
    offset: float = 0.
    rate: float = 1.
    aligned: bool = False
    sourceDuration: float | None = None
    rateRampSeconds: float = 0.
    style: str = "crossfade"


@dataclass(frozen=True)
class CueRefinement:
    transition: MixTransition | None = None

    def to_api(self):
        return asdict(self)


@dataclass(frozen=True)
class CueClip:
    song: str
    duration: float
    position: float
    pcm: str
    signature: list[int]
    cuePosition: float


@dataclass(frozen=True)
class CueGuide:
    position: int
    vector: tuple[float, ...]
    mel: tuple[float, ...]
    energy: float
    periodicity: float


@dataclass(frozen=True)
class CuePolicy:
    sampleRate: int
    envelopeRate: int
    windowSeconds: int
    minimumBpm: float
    maximumBpm: float
    pulseConfidence: float
    percussiveGate: float
    attackScale: float
    maxBpmDelta: float
    fadeSeconds: float
    rateRampSeconds: float
    cueSkipWeight: float
    minimumSimilarity: float
    cueGuideImprovement: float
    softFadeSeconds: float


@dataclass(frozen=True)
class CuePreparation:
    status: str = "unavailable"
    source: CueClip | None = None
    target: CueClip | None = None
    policy: CuePolicy | None = None
    reference: CueGuide | None = None
    entries: tuple[CueGuide, ...] = ()

    def to_api(self):
        return asdict(self)


@dataclass
class PresetMatches:
    songs: list
    partial: bool
    transitions: list[MixTransition]
    enrichment: list[str] = field(default_factory=list)
    reserve: list[str] = field(default_factory=list)
    insertAt: int | None = None

    def to_api(self):
        return {"songs": self.songs, "partial": self.partial,
                "transitions": [asdict(item) for item in self.transitions],
                "enrichment": self.enrichment, "reserve": self.reserve,"insertAt":self.insertAt}


@dataclass
class Contributor:
    id: str
    tracksRate: int
    passagesRate: int
    server: bool = False


@dataclass
class Contributors:
    count: int
    tracksRate: int
    passagesRate: int
    devices: list[Contributor]
    more: bool
    unidentified: int
    rateSeconds: int
    activeSeconds: int

    def to_api(self):
        return asdict(self)
