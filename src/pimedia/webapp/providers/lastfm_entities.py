"""Données Last.fm et formats de conservation indépendants de l'accès réseau."""
from dataclasses import asdict, dataclass
from typing import Optional

from ...shared.providers.musicbrainz.parsing import mbid


@dataclass(frozen=True)
class SimilarArtist:
    name: str
    mbid: Optional[str]
    match: float

    def to_api(self):
        return asdict(self)


@dataclass(frozen=True)
class PreservedSimilarArtists:
    name: str
    artists: tuple

    def to_api(self):
        return {"name": self.name, "artists": [artist.to_api() for artist in self.artists]}

    @classmethod
    def from_cache(cls, data):
        return cls(data["name"], tuple(SimilarArtist(**artist) for artist in data["artists"]))


@dataclass(frozen=True)
class PreservedImport:
    accepted: bool = False
    added: int = 0
    artist: str = ""

    def to_api(self):
        return asdict(self)


def valid_mbid(value):
    try:
        return mbid(value)
    except ValueError:
        return None
