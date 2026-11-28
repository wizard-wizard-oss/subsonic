"""Projections typées des lectures Subsonic déjà utilisées par la bibliothèque."""
from collections import deque

from ..library.cache import TtlCache
from ..library.catalog import album_card, visible
from ..subsonic import Credentials, SubsonicError, SubsonicUnreachable
from .entities import Album, PAGE_SIZE, SEED_ATTEMPTS, Seed, SUGGESTION_PAGES
from .families import family_of
from .selection import AlbumSelection

UNAVAILABLE = (SubsonicError, SubsonicUnreachable)


class HomeCatalog:
    def __init__(self, library, listening):
        self.library, self.listening = library, listening
        self.cache = TtlCache(60)

    def song(self, user, identity):
        try:
            return self.cache.get(("song", user.id, identity), lambda: Seed.of(self.library.song(user, identity)))
        except UNAVAILABLE:
            return None

    def album(self, user, identity):
        try:
            raw = self.library.album_brief(user, identity)
            return Album.of(raw) if raw.get("id") else None
        except UNAVAILABLE:
            return None

    def current(self, user):
        try:
            queue = self.listening.play_queue(user)
        except UNAVAILABLE:
            return None
        songs, index = queue["songs"], queue["index"]
        if songs and 0 <= index < len(songs) and str(songs[index]["id"]) == queue["currentId"]:
            return Seed.of(songs[index])
        return None

    @staticmethod
    def album_seed(raw):
        album = Album.of(raw)
        return Seed(album.id, "", album.artist_id, album.artist, album.id, album.name, album.genre, album.cover_id)

    def artist_seeds(self, user, artists, folders):
        seeds = []
        for artist in artists[:SEED_ATTEMPTS]:
            try:
                data = folders.artist(user, artist["id"])
                if data.get("id3Id"):
                    albums = self._artist_albums(user, data["id3Id"])
                    seeds.extend(self.album_seed(album.to_api()) for album in albums[:1])
            except (LookupError, *UNAVAILABLE):
                continue
        return tuple(seeds)

    def suggestions(self, user, seed, excluded=()):
        if not seed.genre:
            return ()
        start = Album(seed.album_id, seed.album, seed.artist)
        selection = AlbumSelection((*excluded, start))
        for page in range(SUGGESTION_PAGES):
            try:
                result = self.library.albums(user, "genre", seed.genre, page)
            except UNAVAILABLE:
                break
            for raw in result["albums"]:
                selection.add(Album.of(raw))
            if len(selection.found) >= PAGE_SIZE or not result["hasMore"]:
                break
        return tuple(selection.found[:PAGE_SIZE])

    def _artist_albums(self, user, artist_id):
        def load():
            raw = self.library.subsonic.call(Credentials.of(user), "getArtist", [("id", artist_id)])
            return tuple(Album.of(album_card(album)) for album in visible((raw.get("artist") or {}).get("album")))
        return self.cache.get(("artist", user.id, artist_id), load)

    def related(self, user, seed, excluded=()):
        selection = AlbumSelection(excluded)
        if seed.artist_id:
            try:
                artists = self.library.similar_artists(user, seed.artist_id)
                for artist in artists[:PAGE_SIZE]:
                    identity = str(artist["id"])
                    if identity in ("", "-1", seed.artist_id):
                        continue
                    try:
                        for album in self._artist_albums(user, identity):
                            if selection.add(album):
                                break
                    except UNAVAILABLE:
                        continue
            except UNAVAILABLE:
                pass
        if len(selection.found) < PAGE_SIZE:
            for album in self.suggestions(user, seed, (*excluded, *selection.found)):
                selection.add(album)
        return tuple(selection.found[:PAGE_SIZE])

    def family_albums(self, user, family, excluded=()):
        try:
            genres = [genre["name"] for genre in self.library.genres(user) if family_of(genre["name"]) == family]
        except UNAVAILABLE:
            return ()
        pending = deque((genre, 0, deque()) for genre in genres)
        selection, requests = AlbumSelection(excluded), 0
        while pending and len(selection.found) < PAGE_SIZE:
            genre, page, albums = pending.popleft()
            if not albums:
                if requests == SUGGESTION_PAGES:
                    continue
                requests += 1
                albums = self._genre_page(user, genre, page)
                if not albums:
                    continue
                page += 1
            album = albums.popleft()
            if album is None:
                continue
            selection.add(album)
            pending.append((genre, page, albums))
        return tuple(selection.found)

    def _genre_page(self, user, genre, page):
        try:
            result = self.cache.get(("genre", user.id, genre, page),
                                    lambda: self.library.albums(user, "genre", genre, page))
            # Un marqueur vide évite de relire une page déjà terminée.
            albums = deque(Album.of(raw) for raw in result["albums"])
            if not result["hasMore"]:
                albums.append(None)
            return albums
        except UNAVAILABLE:
            return deque()
