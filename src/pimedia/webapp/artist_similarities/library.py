"""Résolution par l'API Subsonic, toujours avec les droits du compte demandeur."""
from ...shared.text import normalize
from ..library.cache import TtlCache
from ..library.catalog import as_list
from ..subsonic import Credentials, SubsonicError, SubsonicUnreachable
from .entities import LOCAL_SECONDS, MAX_CANDIDATES, RelatedLibraryArtist


class LibraryMatches:
    def __init__(self, subsonic, local_names=None):
        self.subsonic = subsonic
        self.local_names = local_names
        self.cache = TtlCache(LOCAL_SECONDS)

    def prioritized(self, user, suggestions):
        """Résout d'abord les noms repérés dans l'index de dossiers, sans exclure les artistes ID3 seuls."""
        if not suggestions or self.local_names is None:
            return suggestions
        try:
            names = self.cache.get(("indexed-names", user.id), lambda: self.local_names(user))
        except (SubsonicError, SubsonicUnreachable):
            return suggestions
        return sorted(suggestions, key=lambda a: normalize(a.name) not in names)

    def artist(self, user, identity):
        return self.cache.get(("artist", user.id, identity), lambda:
                              self.subsonic.call(Credentials.of(user), "getArtist", [("id", identity)]).get("artist") or {})

    def native(self, user, identity):
        return self.cache.get(("native", user.id, identity), lambda: self._native(user, identity))

    def _native(self, user, identity):
        """Subsonic peut renvoyer les proches de « Null » après l'échec de getInfo : rejeter ce cas."""
        try:
            raw = self.subsonic.call(Credentials.of(user), "getArtistInfo2", [
                ("id", identity), ("count", MAX_CANDIDATES), ("includeNotPresent", "false")]).get("artistInfo2") or {}
        except (SubsonicError, SubsonicUnreachable):
            return ()
        if not any(raw.get(key) for key in ("biography", "musicBrainzId", "lastFmUrl")):
            return ()
        return tuple(RelatedLibraryArtist(str(a["id"]), str(a["name"]), a.get("coverArt") or "",
                                          int(a.get("albumCount") or 0), ("lastfm",))
                     for a in as_list(raw.get("similarArtist")) if a.get("name") and a.get("id") not in (None, "", "-1", -1))

    def resolve(self, user, suggestion):
        key = (user.id, normalize(suggestion.name), suggestion.mbid)
        def find():
            try:
                raw = self.subsonic.call(Credentials.of(user), "search3", [
                    ("query", suggestion.name), ("artistCount", MAX_CANDIDATES), ("albumCount", 0), ("songCount", 0)])
            except (SubsonicError, SubsonicUnreachable):
                return None
            artists = as_list((raw.get("searchResult3") or {}).get("artist"))
            matches = {str(a["id"]): a for a in artists if a.get("id") not in (None, "", "-1", -1)
                       and normalize(a.get("name")) == normalize(suggestion.name)}
            if len(matches) != 1:
                return None
            return next(iter(matches.values()))
        match = self.cache.get(key, find)
        if match is None:
            return None
        return RelatedLibraryArtist(str(match["id"]), str(match["name"]), match.get("coverArt") or "",
                                    int(match.get("albumCount") or 0), suggestion.sources, suggestion.reverse_sources)
