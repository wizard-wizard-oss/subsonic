"""Suggestions publiques et correspondances visibles dans la bibliothèque."""
from dataclasses import asdict, dataclass

SOURCES = ("lastfm", "deezer", "musicbrainz")
COMPLEMENT_SOURCES = SOURCES[1:]
DEFAULT_LIMIT = 15
MAX_CANDIDATES = 100
REFRESH_SECONDS = 7 * 86400
LOCAL_SECONDS = 3600
LOCAL_PARALLEL = 4


@dataclass(frozen=True)
class ArtistSuggestion:
    name: str
    mbid: str = ""
    sources: tuple = ()
    reverse_sources: tuple = ()

    def to_api(self):
        return asdict(self)


@dataclass(frozen=True)
class RelatedLibraryArtist:
    id: str
    name: str
    coverId: str = ""
    albumCount: int = 0
    sources: tuple = ()
    reverse_sources: tuple = ()

    def to_api(self):
        data = asdict(self)
        data.pop("reverse_sources")
        return dict(data, sourceKeys=["artist.similar_source_" + source +
                                     ("_inverse" if source in self.reverse_sources else "") for source in self.sources])


@dataclass(frozen=True)
class ProviderCheck:
    source: str
    checked_at: int = 0
    succeeded_at: int = 0
    next_check_at: int = 0
    error: str = ""

    def to_api(self):
        return dict(source=self.source, checkedAt=self.checked_at, succeededAt=self.succeeded_at,
                    nextCheckAt=self.next_check_at, error=self.error)


@dataclass(frozen=True)
class SimilarArtistsPage:
    artists: tuple = ()
    complete: bool = False
    checks: tuple = ()

    def to_api(self):
        return {"artists": [artist.to_api() for artist in self.artists], "complete": self.complete,
                "checks": [check.to_api() for check in self.checks]}


@dataclass(frozen=True)
class ArtistRelations:
    name: str
    artists: tuple = ()
    checks: tuple = ()
    reciprocal: bool = False

    @property
    def complete(self):
        checked = {check.source for check in self.checks if check.succeeded_at and not check.error}
        return all(source in checked for source in COMPLEMENT_SOURCES)

    def to_api(self):
        return {"name": self.name, "artists": [artist.to_api() for artist in self.artists],
                "checks": [asdict(check) for check in self.checks], "complete": self.complete,
                "reciprocal": self.reciprocal}

    @classmethod
    def from_cache(cls, raw):
        return cls(raw["name"], tuple(ArtistSuggestion(a["name"], a.get("mbid") or "", tuple(a["sources"]),
                                                      tuple(a.get("reverse_sources", ()))) for a in raw["artists"]),
                   tuple(ProviderCheck(**check) for check in raw.get("checks", ())), bool(raw.get("reciprocal")))
