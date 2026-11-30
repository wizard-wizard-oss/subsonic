"""Signaux personnels : écoutes confirmées, favoris existants et envois attribués."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import PurePosixPath

from ..subsonic import SubsonicError, SubsonicUnreachable
from .entities import CATALOG_PARALLEL, PROFILE_SIZE, SOURCE_PAGES, Seed, TasteSignal, UPLOAD_SAMPLE

UNAVAILABLE = (SubsonicError, SubsonicUnreachable)


class HomeSources:
    """Signaux d'un compte. Les écoutes sont relues à chaque fois (base locale, titres gardés par le catalogue) : une
    écoute compte tout de suite. Favoris et envois, lents à lire dans Subsonic, sont gardés par compte avec un cache
    (RefreshingCache), partagés par les sélections et les compilations ; `forget` les fait relire (favori changé)."""

    def __init__(self, history, catalog, favorites, uploads, attribution, library, cache=None):
        self.history, self.catalog, self.favorites = history, catalog, favorites
        self.uploads, self.attribution, self.library = uploads, attribution, library
        self.cache = cache

    def signals(self, user):
        with ThreadPoolExecutor(2) as pool:
            library = pool.submit(self._library_signals, user)
            signals = self._history(user)
            if not signals and (current := self.catalog.current(user)):
                signals.append(TasteSignal(current, "queue"))
            return tuple(signals) + library.result()

    def forget(self, user):
        if self.cache is not None:
            self.cache.forget(("library", user.id))

    def _library_signals(self, user):
        if self.cache is None:
            return self._read_library(user)
        return self.cache.get(("library", user.id), lambda: self._read_library(user))

    def _read_library(self, user):
        """Favoris et envois sont indépendants : ils sont lus en même temps."""
        with ThreadPoolExecutor(2) as pool:
            favorites, uploads = pool.submit(self._favorites, user), pool.submit(self._uploads, user)
            return (tuple(TasteSignal(seed, "favorites") for seed in favorites.result())
                    + tuple(TasteSignal(seed, "uploads") for seed in uploads.result()))

    def _history(self, user):
        entries = self.history.signals(user)
        with ThreadPoolExecutor(CATALOG_PARALLEL) as pool:
            seeds = pool.map(lambda entry: self.catalog.song(user, entry.song_id), entries)
            return [TasteSignal(seed, "history", entry.plays) for entry, seed in zip(entries, seeds) if seed]

    def _favorites(self, user):
        seeds = []
        for index in range(SOURCE_PAGES):
            try:
                page = self.favorites.page(user, index)
            except UNAVAILABLE:
                break
            seeds.extend(Seed.of(song) for song in page.songs)
            seeds.extend(self.catalog.album_seed(album) for album in page.albums)
            if not seeds and page.artists:
                seeds.extend(self.catalog.artist_seeds(user, page.artists, self.favorites.folders))
            if len(seeds) >= PROFILE_SIZE or not page.has_more:
                break
        return seeds[:PROFILE_SIZE]

    def _uploads(self, user):
        origins = self.uploads.history.user_origins(user.id, self.uploads.library_key, UPLOAD_SAMPLE)
        with ThreadPoolExecutor(CATALOG_PARALLEL) as pool:
            return tuple(seed for seed in pool.map(lambda origin: self._uploaded_album(user, origin), origins) if seed)

    def _uploaded_album(self, user, origin):
        title = PurePosixPath(origin.path).name
        try:
            for album in self.library.search(user, title)["albums"]:
                if self.attribution.matches(user, album["id"], origin.path):
                    return self.catalog.album_seed(album)
        except UNAVAILABLE:
            return None
        return None
