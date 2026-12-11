"""Conservation des relations : une clé par artiste, union, réciprocité et états des compléments."""
import threading
import time

from ...shared.providers.cache import CachedMetadata
from ...shared.text import normalize
from .entities import ArtistRelations, ArtistSuggestion
from .merging import merge_suggestions


class ArtistRelationsCache:
    prefix = "artist-relations:"

    def __init__(self, store, clock=time.time):
        self.store, self.clock = store, clock
        self._lock = threading.RLock()

    @classmethod
    def key(cls, name):
        if not isinstance(name, str) or not normalize(name):
            raise ValueError("artist.similar_invalid")
        return cls.prefix + normalize(name)

    def get(self, name):
        with self._lock:
            entry = self.store.get(self.key(name))
            return ArtistRelations.from_cache(entry.data) if entry else None

    def add(self, name, artists=(), checks=()):
        """Les relations et leurs inverses sont validées ensemble, sans marquer les voisins comme consultés."""
        with self._lock:
            old = self.get(name) or ArtistRelations(name)
            checked = {check.source: check for check in old.checks}
            for check in checks:
                previous = checked.get(check.source)
                if previous is None or check.checked_at >= previous.checked_at:
                    checked[check.source] = check
            merged = merge_suggestions(old.artists, artists, name)
            state = ArtistRelations(old.name, merged, tuple(checked.values()), reciprocal=True)
            if old == state:
                return state
            updates = {self.key(name): state}
            if old.artists != merged or not old.reciprocal:
                self._add_inverses(state, updates)
            now = int(self.clock())
            self.store.save_many(CachedMetadata(key, row.to_api(), now) for key, row in updates.items())
            return state

    def _add_inverses(self, state, updates):
        for neighbour in state.artists:
            direct = tuple(source for source in neighbour.sources if source not in neighbour.reverse_sources)
            if not direct:
                continue
            key = self.key(neighbour.name)
            old = updates.get(key) or self.get(neighbour.name) or ArtistRelations(neighbour.name)
            inverse = ArtistSuggestion(state.name, sources=direct, reverse_sources=direct)
            merged = merge_suggestions(old.artists, (inverse,), old.name)
            if merged != old.artists:
                updates[key] = ArtistRelations(old.name, merged, old.checks, old.reciprocal)
