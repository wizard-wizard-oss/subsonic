"""Signaux personnels : écoutes confirmées, favoris existants et envois attribués."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import PurePosixPath

from ..subsonic import SubsonicError, SubsonicUnreachable
from .entities import CATALOG_PARALLEL, PROFILE_SIZE, SOURCE_PAGES, Seed, TasteSignal, UPLOAD_SAMPLE

UNAVAILABLE = (SubsonicError, SubsonicUnreachable)


class HomeSources:
    def __init__(self, history, catalog, favorites, uploads, attribution, library):
        self.history, self.catalog, self.favorites = history, catalog, favorites
        self.uploads, self.attribution, self.library = uploads, attribution, library

    def signals(self, user):
        signals = self._history(user)
        if not signals and (current := self.catalog.current(user)):
            signals.append(TasteSignal(current, "queue"))
        signals.extend(TasteSignal(seed, "favorites") for seed in self._favorites(user))
        signals.extend(TasteSignal(seed, "uploads") for seed in self._uploads(user))
        return tuple(signals)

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
