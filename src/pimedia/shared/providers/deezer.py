"""Deezer : liens, playlists et popularité des titres d'un album ; transport, cache et cadence communs."""
from dataclasses import asdict, dataclass
from urllib.parse import urlencode

from .http import HttpClient
from .cache import MemoryStore
from .metadata import MIN_BACKOFF, ProviderUnavailable, PublicMetadata
from ..text import normalize

API = "https://api.deezer.com/"
PAGE = 100
ALBUM_SEARCH_PAGES = 5


class DeezerNotFound(LookupError):
    """Deezer répond 200 avec une erreur : élément privé ou inexistant."""


@dataclass(frozen=True)
class DeezerTrack:
    title: str
    artist: str
    album: str = ""
    duration: int = 0
    image: str = ""
    rank: int = 0

    def to_api(self):
        return asdict(self)


@dataclass(frozen=True)
class DeezerPlaylist:
    name: str
    tracks: tuple


@dataclass(frozen=True)
class DeezerArtist:
    id: int
    name: str

    def to_api(self):
        return asdict(self)


class Deezer(PublicMetadata):
    prefix = "deezer:"
    interval = 0.25
    ttl = 7 * 86400
    unavailable_code = "deezer.unavailable"

    def __init__(self, http=None, store=None, **options):
        super().__init__(store or MemoryStore(), http or HttpClient(timeout=12), **options)

    def _get(self, path, cache=False):
        # Les albums sont conservés une semaine ; les imports de playlists relisent leur contenu actuel.
        return self.fetch(path, API + path, read=self._read, ttl=self.ttl if cache else 0).data

    def _read(self, address):
        data = self.http.get_json(address)
        if not isinstance(data, dict):
            raise ProviderUnavailable("deezer.unavailable")
        if str((data.get("error") or {}).get("code")) == "4":
            self.pacer.hold(MIN_BACKOFF)
            raise ProviderUnavailable("discovery.rate_limited")
        if data.get("error"):
            raise DeezerNotFound()
        return data

    def related_artists(self, name):
        """Une identité exacte et unique, puis une page bornée de proches ; cache partagé sept jours."""
        query = urlencode(dict(q=name, limit=PAGE))
        search = self._get("search/artist?" + query, cache=True)
        matches = {a["id"] for a in search.get("data") or []
                   if type(a.get("id")) is int and normalize(a.get("name")) == normalize(name)}
        if len(matches) != 1 or search.get("next"):
            return ()
        identity = matches.pop()
        found = self._get("artist/%s/related?%s" % (identity, urlencode(dict(limit=PAGE))), cache=True)
        return tuple(DeezerArtist(a["id"], a["name"]) for a in (found.get("data") or [])[:PAGE]
                     if type(a.get("id")) is int and a.get("name") and a["id"] != identity
                     and normalize(a["name"]) != normalize(name))

    def album_tracks(self, artist, title):
        """Album exact, puis titres avec leur rank ; aucun appel individuel par titre."""
        identity = self._album_id(artist, title)
        if identity is None:
            return ()
        album = self._get("album/" + str(identity), cache=True)
        if not self._same_album(album, artist, title):
            return ()
        page, tracks, offset = album.get("tracks") or {}, [], 0
        while True:
            items = page.get("data") or []
            tracks.extend(DeezerTrack(t.get("title", ""), (t.get("artist") or {}).get("name", artist), title,
                                      int(t.get("duration") or 0), rank=max(0, int(t.get("rank") or 0))) for t in items)
            offset += len(items)
            if not items or not page.get("next"):
                return tuple(tracks)
            page = self._get("album/%s/tracks?%s" % (identity, urlencode(dict(index=offset, limit=PAGE))), cache=True)

    def _album_id(self, artist, title):
        for page in range(ALBUM_SEARCH_PAGES):
            found = self._get("search/album?" + urlencode(dict(q=title, index=page * PAGE, limit=PAGE)), cache=True)
            items = found.get("data") or []
            for album in items:
                if self._same_album(album, artist, title):
                    return album["id"]
            if not items or not found.get("next"):
                break
        return None

    @staticmethod
    def _same_album(album, artist, title):
        return (normalize(album.get("title")) == normalize(title)
                and normalize((album.get("artist") or {}).get("name")) == normalize(artist))

    def track(self, track_id):
        data = self._get("track/" + str(track_id))
        if not data.get("title"):
            raise DeezerNotFound(track_id)
        return DeezerTrack(data["title"], (data.get("artist") or {}).get("name", ""),
                           image=(data.get("album") or {}).get("cover_medium", ""))

    def playlist(self, playlist_id, max_tracks):
        name = str(self._get("playlist/" + playlist_id).get("title") or "Deezer")[:100]
        tracks, index = [], 0
        while len(tracks) < max_tracks:
            page = self._get("playlist/%s/tracks?%s" % (playlist_id, urlencode([("index", index), ("limit", PAGE)])))
            items = page.get("data") or []
            tracks += [DeezerTrack(t.get("title"), (t.get("artist") or {}).get("name"), (t.get("album") or {}).get("title"),
                                   int(t.get("duration") or 0)) for t in items]
            index += len(items)
            if not items or not page.get("next"):
                break
        return DeezerPlaylist(name, tuple(tracks))
