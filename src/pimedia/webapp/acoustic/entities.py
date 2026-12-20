from dataclasses import asdict, dataclass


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

    def to_api(self):
        from .sampling import FAST_BYTES, FAST_DURATION, interval_for, SECONDS
        return {"status": self.status, "job": self.job.to_api() if self.job else None,
                "interval": interval_for(self.job.duration if self.job else 0), "seconds": SECONDS, "fastBytes": FAST_BYTES, "fastDuration": FAST_DURATION}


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

    def to_api(self):
        return asdict(self)


@dataclass
class Contributor:
    id: str
    tracksRate: int
    passagesRate: int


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
