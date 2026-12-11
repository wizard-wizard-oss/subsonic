"""Last.fm en priorité ; Deezer et styles MusicBrainz complètent une union conservée sans expiration."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import threading
import time

from ...shared.providers.cache import MemoryStore
from ...shared.providers.metadata import MIN_BACKOFF, ProviderUnavailable
from ...shared.text import normalize
from .cache import ArtistRelationsCache
from .entities import (COMPLEMENT_SOURCES, DEFAULT_LIMIT, LOCAL_PARALLEL, MAX_CANDIDATES, REFRESH_SECONDS,
                       ArtistRelations, ArtistSuggestion, ProviderCheck, SimilarArtistsPage)
from .library import LibraryMatches
from .merging import merge_provenance

UNAVAILABLE = (OSError, ValueError, LookupError)


class ArtistSimilarities:
    def __init__(self, subsonic, lastfm=None, deezer=None, musicbrainz=None, store=None, clock=time.time, local_names=None):
        self.local = LibraryMatches(subsonic, local_names)
        self.lastfm, self.deezer, self.musicbrainz = lastfm, deezer, musicbrainz
        backend = store if store is not None else (lastfm.store if lastfm is not None else MemoryStore())
        self.cache = ArtistRelationsCache(backend, clock)
        self.clock, self._guard, self._locks = clock, threading.Lock(), {}

    @property
    def enabled(self):
        return bool(self.deezer or self.musicbrainz or (self.lastfm and self.lastfm.similar_enabled))

    @property
    def offline_lastfm(self):
        return bool(self.lastfm and self.lastfm.has_preserved_cache)

    def _lock(self, key):
        with self._guard:
            return self._locks.setdefault(key, threading.Lock())

    def similar_artists(self, name, limit=DEFAULT_LIMIT):
        self._validate_limit(limit)
        return self._relations(name).artists[:limit]

    @staticmethod
    def _validate_limit(limit):
        if type(limit) is not int or not 1 <= limit <= MAX_CANDIDATES:
            raise ValueError("artist.similar_invalid")

    def _relations(self, name, known=(), *, enrich=True):
        with self._lock(self.cache.key(name)):
            cached = self.cache.get(name)
            state = self.cache.add(name)
            if known:
                state = self.cache.add(name, known)
            elif self.lastfm is not None and (self.offline_lastfm or (enrich and cached is None)):
                try:
                    incoming = (ArtistSuggestion(a.name, a.mbid or "", ("lastfm",))
                                for a in self.lastfm.similar_artists(name, MAX_CANDIDATES))
                    state = self.cache.add(name, incoming)
                except UNAVAILABLE:
                    pass
            state = state or ArtistRelations(name)
            return self._complete(state) if enrich else state

    def _complete(self, state):
        for source in COMPLEMENT_SOURCES:
            provider = getattr(self, source)
            previous = next((check for check in state.checks if check.source == source), ProviderCheck(source))
            if provider is None or previous.next_check_at > self.clock():
                continue
            incoming, check = self._consult(state.name, provider, previous)
            state = self.cache.add(state.name, incoming, (check,))
        return state

    def _consult(self, name, provider, previous):
        now, source = int(self.clock()), previous.source
        try:
            found = provider.related_artists(name)
        except UNAVAILABLE as error:
            code = str(error) if isinstance(error, ProviderUnavailable) else "discovery.unavailable"
            return (), replace(previous, checked_at=now, next_check_at=now + MIN_BACKOFF, error=code)
        incoming = tuple(ArtistSuggestion(a.name, a.id if source == "musicbrainz" else "", (source,)) for a in found)
        return incoming, ProviderCheck(source, now, now, now + REFRESH_SECONDS)

    def for_user(self, user, identity, limit=DEFAULT_LIMIT, *, enrich=True):
        self._validate_limit(limit)
        artist = self.local.artist(user, identity)
        if not artist.get("name"):
            return SimilarArtistsPage()
        name = str(artist["name"])
        cached = self.cache.get(name)
        has_direct_lastfm = cached and any("lastfm" in a.sources and "lastfm" not in a.reverse_sources for a in cached.artists)
        native = () if self.offline_lastfm or has_direct_lastfm else self.local.native(user, identity)
        known = tuple(ArtistSuggestion(a.name, sources=a.sources) for a in native)
        state = self._relations(name, known, enrich=enrich)
        found = self._matches(user, identity, state.artists, native, limit)
        return SimilarArtistsPage(found[:limit], state.complete, state.checks)

    def _matches(self, user, identity, suggestions, native, limit):
        candidates = self.local.prioritized(user, suggestions)
        ranks = {id(candidate): rank for rank, candidate in enumerate(suggestions)}
        by_name = {normalize(a.name): a for a in native}
        def resolve(candidate):
            found = by_name.get(normalize(candidate.name))
            return replace(found, sources=candidate.sources, reverse_sources=candidate.reverse_sources) if found else self.local.resolve(user, candidate)
        with ThreadPoolExecutor(LOCAL_PARALLEL) as pool:
            found, first_rank = {}, {}
            for offset in range(0, len(candidates), LOCAL_PARALLEL):
                batch = candidates[offset:offset + LOCAL_PARALLEL]
                for candidate, artist in zip(batch, pool.map(resolve, batch)):
                    if artist and artist.id != str(identity):
                        rank = ranks[id(candidate)]
                        first_rank[artist.id] = min(rank, first_rank.get(artist.id, rank))
                        old = found.get(artist.id)
                        if old:
                            sources, reverse = merge_provenance(old, artist)
                            artist = replace(old, sources=sources, reverse_sources=reverse)
                        found[artist.id] = artist
                if len(found) >= limit:
                    break
            return tuple(found[key] for key in sorted(found, key=first_rank.__getitem__))
